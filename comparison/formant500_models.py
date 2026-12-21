#!/usr/bin/env python3
"""Approved dual-clock TD-PSOLA models; no build, hosting or private inputs.

SDK Builder and DSP Lab retain compilation/transport/metrics ownership. This
module owns only VoxShift equations, exact declarations and source provenance.
"""
import argparse
from itertools import product
import json
from pathlib import Path
import shutil
import sys

from dsp_lab.provenance import bundle_hashes, sha256, write_json
from formant100_wet import replace_checked
from formant400_models import original_b088

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'evidence/formant-400/sources/S003'
DECLARATION = ROOT / 'evidence/formant-500/agent002-proposal.md'
DECLARATION_SHA = 'a083e09e67751295b7570ef03ccf60ba4735babde97b613866b5b99344155bad'
PROTOCOL = 'f500-tdpsola-waveform-velocity-dual-clock-v1'
OBSERVERS = ('maximum_intervals', 'local_autocorrelation')
KAPPAS = (0., 1/256, 1/64, 1/16, 1/4)
TAUS_MS = (0., 10., 40., 160.)
INACTIVE = ('advance', 'freeze')
DEFINITIONS = {'VOXSHIFT_EXPERIMENTAL_FORMANT': 2, 'F100_EPOCH': 0,
               'F100_TAPER': 2, 'F100_SUPPORT': 0, 'F100_INTERPOLATION': 1}
PARENT_HASHES = {
    'ReferenceWet.h': '821a79e1c2e91ac55683b5a0083f01057ef7cd9e7f73b2fa9144a795076962cb',
    'VoiceEngine.h': '9d74f91724597b638f1ef059c51c3c1a5fee56dbca0866e409cbd70e67a58933',
    'VoxShift.cpp': 'ab199ff8d1ed92cc9f3d0bcd422676861f0d74456fa5cd935bfb3c338e4bd15f',
}
MANIFEST_SHA = '3f784e682141fe121de9f36013aa565b5ebc9b719c9444d3981d3bcc5536bbf5'


def grid():
    return [dict(candidate_id=f'T{i:03d}', agent_number=i, track='T', parent='S003',
        observer=o, phase_velocity_gain=k, frequency_tau_ms=t, inactive_clock=g,
        qualified_sample_rate=48000, exact_anchor=None, definitions=dict(DEFINITIONS))
        for i, (o, k, t, g) in enumerate(product(OBSERVERS, KAPPAS, TAUS_MS, INACTIVE), 5)]


def controls():
    return [dict(candidate_id=name+'-control', exact_anchor=name, control=True,
                 eligible=False, definitions=dict(DEFINITIONS)) for name in ('S003', 'B088')]


FIELDS = r'''
    struct AnalysisEpoch { double at=-1,period=200; };
    static constexpr int AnalysisMarks=512;
    std::array<std::array<AnalysisEpoch,AnalysisMarks>,2> analysisMarks_{};
    std::array<int,2> analysisIndex_{},analysisCount_{};
    std::array<std::array<double,History>,2> phaseHistory_{};
    std::array<double,2> analysisPhase_{},synthesisPhase_{},baseFrequency_{},targetFrequency_{},phaseCorrection_{};
    std::array<double,2> observationAt_{},previousObservedAt_{},energySum_{};
    std::array<int,2> energyWindow_{};
    std::array<std::int64_t,2> seedSample_{},lastAcceptedSample_{};
    std::array<bool,2> phaseSeeded_{},phasePairValid_{},unityClocks_{},waveActive_{};
    double f500FrequencyCoef_=1;
    // Cumulative testable observations are private DSP state, outside the ABI.
    std::array<std::uint64_t,2> acceptedObservations_{},rejectedObservations_{},phaseInnovations_{},rejectedPhasePairs_{},seedCount_{};
'''

METHODS = r'''
    static double cycleWrap(double p){return p-std::floor(p);}
    static double halfWrap(double p){return p-std::floor(p+.5);}
    double coarsePeriod(int ch)const{
        return sr_/std::max(65.,std::min(1000.,static_cast<double>(grainTrackers_[ch].hz)));
    }
    bool retainedAudio(std::int64_t at)const{
        return at>=0&&at<=clock_&&at>=clock_-History+2;
    }
    bool observedPhase(int ch,double at,double& phase)const{
        const auto i=static_cast<std::int64_t>(std::floor(at));
        if(!phaseSeeded_[ch]||i<seedSample_[ch]||i+1>clock_||i<clock_-History+2)return false;
        const double p=phaseHistory_[ch][i%History],q=phaseHistory_[ch][(i+1)%History];
        phase=cycleWrap(p+(at-i)*halfWrap(q-p));return true;
    }
    void resetF500(){
        for(auto& h:phaseHistory_)h.fill(0);
        for(auto& ch:analysisMarks_)for(auto& a:ch)a=AnalysisEpoch{};
        analysisIndex_.fill(0);analysisCount_.fill(0);analysisPhase_.fill(0);synthesisPhase_.fill(0);
        baseFrequency_.fill(220);targetFrequency_.fill(220);phaseCorrection_.fill(0);
        observationAt_.fill(-1);previousObservedAt_.fill(-1);energySum_.fill(0);energyWindow_.fill(0);
        seedSample_.fill(-1);lastAcceptedSample_.fill(-1);phaseSeeded_.fill(false);
        phasePairValid_.fill(false);unityClocks_.fill(true);waveActive_.fill(false);
        acceptedObservations_.fill(0);rejectedObservations_.fill(0);phaseInnovations_.fill(0);
        rejectedPhasePairs_.fill(0);seedCount_.fill(0);
    }
    void pruneF500(int ch){
        const double maximum=sr_/65.;
        while(markCount_[ch]>0){
            const int oldest=(markIndex_[ch]+Marks-markCount_[ch])%Marks;
            if(marks_[ch][oldest].at>=clock_-N-2*maximum-4)break;
            --markCount_[ch];
        }
        while(analysisCount_[ch]>0){
            const int oldest=(analysisIndex_[ch]+AnalysisMarks-analysisCount_[ch])%AnalysisMarks;
            if(analysisMarks_[ch][oldest].at>=clock_-N-3*maximum-4)break;
            --analysisCount_[ch];
        }
    }
    void addAnalysis(int ch,double at,double period){
        analysisMarks_[ch][analysisIndex_[ch]]={at,period};
        analysisIndex_[ch]=(analysisIndex_[ch]+1)%AnalysisMarks;
        analysisCount_[ch]=std::min(AnalysisMarks,analysisCount_[ch]+1);
    }
    void addSynthesis(int ch,double at,double pitch,const AnalysisEpoch* identical=nullptr){
        const AnalysisEpoch* source=identical;
        if(!source)for(int j=0;j<analysisCount_[ch];++j){
            const auto& a=analysisMarks_[ch][(analysisIndex_[ch]+AnalysisMarks-1-j)%AnalysisMarks];
            if(a.at<=at){source=&a;break;}
        }
        if(!source||source->at>at||at-source->at>sr_/65.||source->period<sr_/1000.||source->period>sr_/65.)return;
        marks_[ch][markIndex_[ch]]={at,source->at,source->period,pitch};
        markIndex_[ch]=(markIndex_[ch]+1)%Marks;markCount_[ch]=std::min(Marks,markCount_[ch]+1);
    }
    bool updateWaveGate(int ch,double period){
        const int window=std::max(1,std::min(static_cast<int>(std::ceil(sr_/65.)),static_cast<int>(std::round(period))));
        if(window!=energyWindow_[ch]){
            energySum_[ch]=0;
            for(int j=0;j<window;++j){const auto at=clock_-j;if(!retainedAudio(at))continue;
                const double x=history_[ch][at%History];energySum_[ch]+=x*x;}
            energyWindow_[ch]=window;
        }else{
            const double x=history_[ch][clock_%History];energySum_[ch]+=x*x;
            const auto at=clock_-window;
            if(retainedAudio(at)){const double old=history_[ch][at%History];energySum_[ch]-=old*old;}
            energySum_[ch]=std::max(0.,energySum_[ch]);
        }
        return grainTrackers_[ch].voiced&&energySum_[ch]/window>=1.e-8;
    }
    bool maximumObservation(int ch,double period,double& at,double& previous){
        previous=observationAt_[ch];
        if(previous>=0&&clock_<previous+1.3*period)return false;
        const double start=previous>=0?previous+.7*period:clock_-period;
        const double end=previous>=0?previous+1.3*period:clock_-1;
        const auto lo=static_cast<std::int64_t>(std::ceil(start)),hi=static_cast<std::int64_t>(std::floor(end));
        if(lo>hi||!retainedAudio(lo)||!retainedAudio(hi))return false;
        auto bestAt=lo;float best=history_[ch][lo%History];
        for(auto i=lo+1;i<=hi;++i){const float x=history_[ch][i%History];if(x>best){best=x;bestAt=i;}}
        at=static_cast<double>(bestAt);
        if(bestAt>lo&&bestAt<hi&&retainedAudio(bestAt-1)&&retainedAudio(bestAt+1)){
            const double a=history_[ch][(bestAt-1)%History],b=best,c=history_[ch][(bestAt+1)%History];
            const double den=a-2*b+c;
            if(den< -1.e-20)at+=std::max(-.5,std::min(.5,.5*(a-c)/den));
        }
        observationAt_[ch]=at;return true;
    }
    bool autocorrelationPeriod(int ch,double coarse,double& period)const{
        const int length=std::max(2,static_cast<int>(std::ceil(2*coarse)));
        const int lo=std::max(static_cast<int>(std::ceil(sr_/1000.)),static_cast<int>(std::ceil(coarse*.9375)));
        const int hi=std::min(static_cast<int>(std::floor(sr_/65.)),static_cast<int>(std::floor(coarse*1.0625)));
        if(lo>hi||!retainedAudio(clock_-length+1-hi))return false;
        const auto score=[&](int lag){
            double numerator=0,denominator=0;
            for(int j=0;j<length;++j){
                const double a=history_[ch][(clock_-j)%History],b=history_[ch][(clock_-j-lag)%History];
                numerator+=(a-b)*(a-b);denominator+=a*a+b*b;
            }
            return denominator/(2*length)>=1.e-8?numerator/denominator:2.;
        };
        int bestAt=lo;double best=score(lo);
        for(int lag=lo+1;lag<=hi;++lag){const double d=score(lag);if(d<best){best=d;bestAt=lag;}}
        if(!(best<.3))return false;
        period=bestAt;
        if(bestAt>lo&&bestAt<hi){
            const double a=score(bestAt-1),c=score(bestAt+1),den=a-2*best+c;
            if(den>1.e-20)period+=std::max(-.5,std::min(.5,.5*(a-c)/den));
        }
        return true;
    }
    void seedF500(int ch,double at,double period,double pitch){
        const double elapsed=clock_-at;
        if(!(elapsed>=0&&elapsed<period))return;
        phaseSeeded_[ch]=true;++seedCount_[ch];seedSample_[ch]=clock_;
        baseFrequency_[ch]=targetFrequency_[ch]=sr_/period;phaseCorrection_[ch]=0;
        analysisPhase_[ch]=elapsed/period;synthesisPhase_[ch]=cycleWrap(pitch*elapsed/period);
        unityClocks_[ch]=pitch==1.;
        addAnalysis(ch,at,period);
        const auto& a=analysisMarks_[ch][(analysisIndex_[ch]+AnalysisMarks-1)%AnalysisMarks];
        if(unityClocks_[ch])addSynthesis(ch,at,1.,&a);
        else for(int k=0;k<=1;++k){const double s=at+k*period/pitch;if(s<=clock_)addSynthesis(ch,s,pitch);}
        phaseHistory_[ch][clock_%History]=analysisPhase_[ch];
    }
    void pitchMarks(int ch,double pitch){
        pruneF500(ch);
        const double coarse=coarsePeriod(ch);
        const bool active=updateWaveGate(ch,coarse);waveActive_[ch]=active;
        const bool onset=f400Voiced_[ch]&&!f400PreviousVoiced_[ch];f400PreviousVoiced_[ch]=f400Voiced_[ch];
        if(onset){markIndex_[ch]=0;markCount_[ch]=0;analysisIndex_[ch]=0;analysisCount_[ch]=0;}
        if(!active){observationAt_[ch]=-1;phasePairValid_[ch]=false;phaseCorrection_[ch]=0;}
        if(phaseSeeded_[ch]){
            if(active){
                if(clock_-lastAcceptedSample_[ch]>3*coarse){targetFrequency_[ch]=sr_/coarse;phaseCorrection_[ch]=0;}
                baseFrequency_[ch]+=f500FrequencyCoef_*(targetFrequency_[ch]-baseFrequency_[ch]);
            }
            const double frequency=std::max(65.,std::min(1000.,baseFrequency_[ch]+phaseCorrection_[ch]));
            const double increment=frequency/sr_;
            if(pitch!=1.)unityClocks_[ch]=false;
            if(active||@ADVANCE@){
                analysisPhase_[ch]+=increment;const bool analysisCrossed=analysisPhase_[ch]>=1;
                if(analysisCrossed)analysisPhase_[ch]-=1;
                const double analysisAt=clock_-analysisPhase_[ch]/increment;
                AnalysisEpoch same{analysisAt,sr_/frequency};
                if(analysisCrossed&&f400Voiced_[ch])addAnalysis(ch,same.at,same.period);
                if(unityClocks_[ch]){
                    synthesisPhase_[ch]=analysisPhase_[ch];
                    if(analysisCrossed&&f400Voiced_[ch])addSynthesis(ch,same.at,1.,&same);
                }else{
                    const double synthesisIncrement=pitch*increment;
                    synthesisPhase_[ch]+=synthesisIncrement;const bool crossed=synthesisPhase_[ch]>=1;
                    if(crossed)synthesisPhase_[ch]-=1;
                    if(crossed&&f400Voiced_[ch])addSynthesis(ch,clock_-synthesisPhase_[ch]/synthesisIncrement,pitch);
                }
            }
            phaseHistory_[ch][clock_%History]=analysisPhase_[ch];
        }
        if(!active)return;
        double at=0,previous=0;if(!maximumObservation(ch,coarse,at,previous))return;
        double period=at-previous;
        const bool valid=@PERIOD_OBSERVER@;
        if(!valid||!std::isfinite(period)||period<sr_/1000.||period>sr_/65.
            ||period<.7*coarse||period>1.3*coarse){++rejectedObservations_[ch];return;}
        ++acceptedObservations_[ch];lastAcceptedSample_[ch]=clock_;
        if(!phaseSeeded_[ch])seedF500(ch,at,period,pitch);
        targetFrequency_[ch]=sr_/period;
        double phase=0;
        if(observedPhase(ch,at,phase)){
            double previousPhase=0;
            if(phasePairValid_[ch]&&observedPhase(ch,previousObservedAt_[ch],previousPhase)){
                const double error=halfWrap(-(phase-previousPhase));
                phaseCorrection_[ch]=@KAPPA@*error*(sr_/period);++phaseInnovations_[ch];
            }
            previousObservedAt_[ch]=at;phasePairValid_[ch]=true;
        }else{phasePairValid_[ch]=false;++rejectedPhasePairs_[ch];}
    }
    bool grainAvailable(int ch,float ratio)const{
        const double delayed=static_cast<double>(clock_)-N;bool found=false;
        for(int j=0;j<markCount_[ch];++j){
            const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+j)%Marks];
            const double distance=delayed-mark.at;if(std::fabs(ratio*distance/mark.period)>=1)continue;
            const double at=mark.source+ratio*distance+(ratio-1)*mark.period+8.75*std::min(1.f,std::fabs(formant_));
            const auto i=static_cast<std::int64_t>(std::floor(at));
            if(!(i>=1&&i+2<=clock_&&i-1>=clock_-History+2))return false;found=true;
        }
        return found;
    }
    float grainSample(int ch,float ratio)const{
        const double delayed=static_cast<double>(clock_)-N;float sum=0;
        for(int i=0;i<markCount_[ch];++i){
            const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+i)%Marks];
            const double distance=delayed-mark.at,u=ratio*distance/mark.period;
            if(std::fabs(u)>=1)continue;
            const float w=1.f-static_cast<float>(std::fabs(u));
            sum+=w*historySample(ch,mark.source+ratio*distance+(ratio-1)*mark.period+8.75*std::min(1.f,std::fabs(formant_)))/static_cast<float>(mark.pitch);
        }
        return sum*std::pow(ratio,0.5f);
    }
'''


def _check_parent():
    if (sha256(DECLARATION) != DECLARATION_SHA or bundle_hashes(SOURCE/'src') != PARENT_HASHES
            or sha256(SOURCE/'plugin.json') != MANIFEST_SHA):
        raise ValueError('Approved declaration or exact S003 parent changed')


def patch_model(source, declaration):
    row = {k: v for k, v in declaration.items() if k != 'project_dir'}
    if row not in grid():
        raise ValueError('Expected exact approved F500 declaration')
    if sha256(SOURCE/'src/VoiceEngine.h') != PARENT_HASHES['VoiceEngine.h'] or source != (SOURCE/'src/VoiceEngine.h').read_text():
        raise ValueError('Expected exact S003 parent header')
    source = replace_checked(source, 'static constexpr int History=16384, Marks=128;',
                              'static constexpr int History=16384, Marks=1024;')
    source = replace_checked(source, 'struct Mark { double at=-1,period=200; };',
                              'struct Mark { double at=-1,source=-1,period=200,pitch=1; };')
    source = replace_checked(source, '    int f400HoldFrames_=0;', '    int f400HoldFrames_=0;'+FIELDS)
    start = source.index('    void addMark(int ch,double at,double period){')
    tracking_start = source.index('    void updateF400Tracking(int ch){', start)
    tracking_end = source.index('    void pitchMarks(int ch){', tracking_start)
    end = source.index('#endif\n    int pos_', tracking_end)
    methods = METHODS.replace('@ADVANCE@', str(row['inactive_clock'] == 'advance').lower())
    methods = methods.replace('@KAPPA@', repr(row['phase_velocity_gain']))
    methods = methods.replace('@PERIOD_OBSERVER@', ('previous>=0' if row['observer'] == 'maximum_intervals'
                                                    else 'autocorrelationPeriod(ch,coarse,period)'))
    source = source[:start]+source[tracking_start:tracking_end]+methods+source[end:]
    source = replace_checked(source, '        f400PeriodCoef_=1.0;',
        '        f400PeriodCoef_=1.0;\n        f500FrequencyCoef_='+('1.0;' if not row['frequency_tau_ms'] else
            f'1.0-std::exp(-1.0/({row["frequency_tau_ms"]*0.001:.17g}*sr_));'))
    source = replace_checked(source, '        referenceWet_.reset();', '        resetF500();\n        referenceWet_.reset();')
    source = replace_checked(source, '        pitchMarks(0);pitchMarks(1);',
        '        const double pitchRatio=std::pow(2.,bound(pitch_,-12,12)/12.);\n        pitchMarks(0,pitchRatio);pitchMarks(1,pitchRatio);')
    source = replace_checked(source, 'const float excursion=std::fabs(ratio-1)*(1.f+1.f/ratio)*maximumPeriod+8.75f;',
        'const float excursion=maximumPeriod+std::fabs(ratio-1)*(1.f+1.f/ratio)*maximumPeriod+8.75f;')
    source = replace_checked(source, 'const bool grainActive=std::fabs(c.pitch)<1.e-5f&&c.mode==0&&!c.link\n                &&std::fabs(c.formant)>1.e-5f',
        'const bool grainActive=c.mode==0&&!c.link\n                &&(std::fabs(c.pitch)>1.e-5f||std::fabs(c.formant)>1.e-5f)')
    return source


def _control_header(name):
    if name == 'S003':
        return (SOURCE/'src/VoiceEngine.h').read_text()
    parent = ROOT/'evidence/formant-300/sources/P001/src/VoiceEngine.h'
    return original_b088(parent.read_text())


def generate(output):
    _check_parent()
    output = Path(output).resolve(); output.mkdir(parents=True, exist_ok=False)
    rows, separate = grid(), controls()
    for row in [*rows, *separate]:
        project = output/row['candidate_id']; shutil.copytree(SOURCE, project)
        engine = (_control_header(row['exact_anchor']) if row.get('control') else
                  patch_model((SOURCE/'src/VoiceEngine.h').read_text(), row))
        (project/'src/VoiceEngine.h').write_text(engine); row['project_dir'] = str(project)
        actual = bundle_hashes(project/'src')
        if row.get('control'):
            frozen = ROOT/('evidence/formant-400/finalists-frozen.json' if row['exact_anchor'] == 'S003'
                           else 'evidence/formant-100/finalists-frozen.json')
            expected = {Path(p).name: h for r in json.loads(frozen.read_text())['candidates']
                        if r['candidate_id'] == row['exact_anchor'] for p, h in r['source_sha256'].items()
                        if Path(p).parent.name == 'src'}
            if actual != expected: raise ValueError('Exact control source differs')
        write_json(project/'model-provenance.json', {'protocol': PROTOCOL, 'declaration': row,
            'generator_sha256': sha256(__file__), 'approved_declaration_sha256': DECLARATION_SHA,
            'source_sha256': {'src/'+k: v for k, v in actual.items()},
            'manifest_sha256': sha256(project/'plugin.json'), 'parent_source_sha256': PARENT_HASHES,
            'source_law': 'q=a+F*(t-s)+(F-1)*Ta+8.75*min(1,abs(smoothed Formant)); t=n-2048',
            'dual_clock': 'dpA=f/sr; dpS=P*f/sr; Ta is source period; fixed source cursor',
            'selection_data': 'All F100-F400 including former reserves are DEVELOPMENT; no F500 reserve access.',
            'limits': 'Research only; no identified vendor algorithm, listening, hardware or release acceptance.'})
    manifest = {'protocol': PROTOCOL, 'generator_sha256': sha256(__file__),
        'approved_declaration': {'path': str(DECLARATION), 'sha256': DECLARATION_SHA},
        'parent_source_sha256': PARENT_HASHES, 'candidates': rows, 'separate_controls': separate}
    write_json(output/'candidates.json', manifest); return manifest


def validate_project(candidate, manifest):
    _check_parent()
    if manifest['protocol'] != PROTOCOL or manifest['generator_sha256'] != sha256(__file__):
        raise ValueError('Frozen generator identity differs')
    if manifest['approved_declaration'] != {'path': str(DECLARATION), 'sha256': DECLARATION_SHA}:
        raise ValueError('Approved declaration identity differs')
    if manifest['parent_source_sha256'] != PARENT_HASHES:
        raise ValueError('Parent source declaration differs')
    expected = grid()+controls()
    rows = manifest['candidates']+manifest['separate_controls']
    if [{k:v for k,v in r.items() if k!='project_dir'} for r in rows] != expected or candidate not in rows:
        raise ValueError('Exact declarations differ')
    project = Path(candidate['project_dir']); provenance_path = project/'model-provenance.json'
    provenance = json.loads(provenance_path.read_text())
    sources = {'src/'+k:v for k,v in bundle_hashes(project/'src').items()}
    if (provenance['declaration'] != candidate or provenance['source_sha256'] != sources
            or provenance['protocol'] != PROTOCOL or provenance['parent_source_sha256'] != PARENT_HASHES
            or provenance['generator_sha256'] != sha256(__file__)
            or provenance['approved_declaration_sha256'] != DECLARATION_SHA
            or provenance['manifest_sha256'] != sha256(project/'plugin.json')
            or sha256(project/'plugin.json') != MANIFEST_SHA):
        raise ValueError('Project provenance/source identity differs')
    expected_header = (_control_header(candidate['exact_anchor']) if candidate.get('control') else
                       patch_model((SOURCE/'src/VoiceEngine.h').read_text(), candidate))
    if (project/'src/VoiceEngine.h').read_text() != expected_header:
        raise ValueError('Project is not exact declared transformation')
    expected_sources = {'src/'+k:v for k,v in PARENT_HASHES.items()}
    expected_sources['src/VoiceEngine.h'] = sha256(project/'src/VoiceEngine.h')
    if sources != expected_sources:
        raise ValueError('Nonengine source tree is not exact approved parent')
    return {'source_sha256': sources, 'manifest_sha256': sha256(project/'plugin.json'),
            'model_provenance_sha256': sha256(provenance_path), 'generator_sha256': sha256(__file__),
            'approved_declaration_sha256': DECLARATION_SHA}


def load_candidate(path, identifier):
    manifest = json.loads(Path(path).read_text())
    matches = [r for r in manifest['candidates']+manifest['separate_controls']
               if r['candidate_id'] == identifier]
    if len(matches) != 1: raise ValueError('Unknown exact F500 candidate ID')
    validate_project(matches[0], manifest)
    return sys.modules[__name__], manifest, matches[0]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    generate(parser.parse_args().output)
