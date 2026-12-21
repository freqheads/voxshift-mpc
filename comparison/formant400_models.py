#!/usr/bin/env python3
"""Predeclared F400 tracker/history models; no hosting or reserved-data access.

These plugin-owned DSP hypotheses extend P001. They are not claims about the
vendor's algorithm. Generic building, hosting and provenance stay in the SDK
and DSP Lab. See evidence/formant-400/MODEL_DECLARATION.md.
"""
import argparse
from itertools import product
import json
from pathlib import Path
import shutil

from dsp_lab.provenance import bundle_hashes, sha256, write_json
from formant100_wet import replace_checked

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'evidence/formant-300/sources/P001'
PROTOCOL = 'f400-first-peak-persistent-clock-tracker-history-v1'
CLOCKS = ('peak', 'persistent_first_peak')
HOPS = (64, 128, 192, 384)
TAUS_MS = (0., 15.)
HOLDS_MS = (0., 10., 25., 50., 100.)
ADVANCE = 8.75
DEFINITIONS = {'VOXSHIFT_EXPERIMENTAL_FORMANT': 2, 'F100_EPOCH': 0,
               'F100_TAPER': 2, 'F100_SUPPORT': 0, 'F100_INTERPOLATION': 1}
EQUATIONS = {
    'source': 'q=m+r*(t-m)+(r-1)*T_m+8.75*min(1,abs(smoothed F)); t=clock-N',
    'support': '|r*(t-m)/T_m|<1; triangle w=1-|r*(t-m)/T_m|',
    'output': 'sqrt(r)*sum(w*x(q)); exact causal Catmull-Rom stencil; no fitted gain/phase/delay',
    'period': 'Ttarget=sr/max(65,grainTracker.hz); first effective acquisition snaps T; later voiced T+=a*(Ttarget-T)',
    'period_coefficient': 'a=1 if tau=0, else 1-exp(-1/(0.001*tau_ms*sr))',
    'voicing': 'Tracker.voiced persists between analyses; raw true refreshes ceil(0.001*hold_ms*sr) remaining frames; raw false holds last smoothed T, then deactivates',
    'peak': 'search positive maximum over previous+[.7T,1.3T], wait until clock>=previous+1.3T; reacquisition clears mark sequence',
    'persistent_seed': 'once/reset: maximum over [clock-T,clock-1]; add seed m; p=(clock-m)/T, account any crossed cycle',
    'persistent_clock': 'after seed every sample p+=1/T even while unvoiced; if p>=1 then p-=1 and m=clock-p*T; emit only while effectively voiced',
    'gap': 'period and persistent phase survive unvoiced gaps; mark-list reset/pruning is independent of persistent phase; no chase of missing historical peaks',
    'bound': 'T_m<=sr/65; |q-t|<=abs(r-1)*(1+1/r)*(sr/65)+8.75; require E+3<N and N+E+3<History',
    'availability': 'at least one stored supported grain and every stored supported grain must have its full causal retained cubic stencil; this is not a guarantee that all theoretical window marks exist',
    'retention': 'History=16384; Marks=128; remove overwritten oldest marks using logical ring traversal',
    'limits': 'Fidelity qualified only at48kHz. Nearzero ramp inherited engineering regularization; no identified vendor continuity or mechanism.',
}


def grid():
    """Return exactly80 unique non-anchor declarations R005–R084."""
    return [dict(agent_number=i, candidate_id=f'R{i:03d}', track='R', parent='P001',
        clock_mode=clock, analysis_hop_decimated=hop, period_tau_ms=tau,
        voiced_hold_ms=hold, source_read_advance_samples=ADVANCE,
        exact_anchor=None, qualified_sample_rate=48000, definitions=dict(DEFINITIONS))
        for i, (clock, hop, tau, hold) in enumerate(product(CLOCKS, HOPS, TAUS_MS, HOLDS_MS), 5)]


def controls():
    """Separate controls are declarations, never development-eligible candidates."""
    return [dict(candidate_id=name,definitions=dict(DEFINITIONS),exact_anchor=anchor,
                 control=True,control_kind=kind)
        for name,anchor,kind in [('B088-control','B088','source-exact'),
            ('P001-control','P001','source-exact'),
            ('P001-availability-control',None,'availability-pruning-only')]]


def patch_availability(source):
    """Add explicit support/stencil guards without changing P001 tracker state."""
    source = replace_checked(source, 'static constexpr int History=16384, Marks=64;',
                             'static constexpr int History=16384, Marks=128;')
    source = replace_checked(source, 'const auto& mark=marks_[ch][i];',
        'const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+i)%Marks];')
    source = replace_checked(source, '        const auto& tracker=grainTrackers_[ch];\n        double period=sr_/std::max(65.f,tracker.hz);',
        '''        // Prune independently of voicing; never treat overwritten slots as epochs.
        while(markCount_[ch]>0){
            const int oldest=(markIndex_[ch]+Marks-markCount_[ch])%Marks;
            if(marks_[ch][oldest].at>=clock_-History+2)break;
            --markCount_[ch];
        }
        const auto& tracker=grainTrackers_[ch];
        double period=sr_/std::max(65.f,tracker.hz);''')
    helper = '''    bool grainAvailable(int ch,float ratio)const{
        const double delayed=static_cast<double>(clock_)-N;
        bool found=false;
        for(int j=0;j<markCount_[ch];++j){
            const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+j)%Marks];
            const double distance=delayed-mark.at;
            if(std::fabs(ratio*distance/mark.period)>=1)continue;
            const double at=mark.at+ratio*distance+(ratio-1)*mark.period+8.75*std::min(1.f,std::fabs(formant_));
            const auto i=static_cast<std::int64_t>(std::floor(at));
            if(!(i>=1&&i+2<=clock_&&i-1>=clock_-History+2))return false;
            found=true;
        }
        return found;
    }
'''
    source = replace_checked(source, '    float grainSample(int ch,float ratio)const{',
                             helper+'    float grainSample(int ch,float ratio)const{')
    source = replace_checked(source, '        float ratio=std::pow(2.f,bound(formant_,-12,12)/12);',
        '''        float ratio=std::pow(2.f,bound(formant_,-12,12)/12);
        const bool grainAvailableNow[2]={grainAvailable(0,ratio),grainAvailable(1,ratio)};''')
    start = source.index('#if F100_SUPPORT == 0 && F100_INTERPOLATION == 0 && F100_EPOCH == 0')
    end = source.index('            const bool grainActive=', start)
    source = source[:start]+'''            // Uniform bound covers every stored mark period, not just current tracking.
            const float maximumPeriod=sr_/65.f;
            const float excursion=std::fabs(ratio-1)*(1.f+1.f/ratio)*maximumPeriod+8.75f;
            const bool sourceBounded=excursion+3.f<N&&N+excursion+3.f<History;
'''+source[end:]
    source = replace_checked(source, 'tracker.voiced&&required<N&&markCount_[ch]>=3;',
                             'tracker.voiced&&sourceBounded&&markCount_[ch]>=3&&grainAvailableNow[ch];')
    source = replace_checked(source, 'if(grainMix_[ch]>1.e-7f)wet+=',
                             'if(grainAvailableNow[ch]&&grainMix_[ch]>1.e-7f)wet+=')
    return source


def patch_model(source, declaration):
    """Return one declared own DSP variant; reject unrecognized parameter sets."""
    row = {k:v for k,v in declaration.items() if k!='project_dir'}
    if row not in grid():
        raise ValueError('Model must exactly match a predeclared F400 row')
    source = patch_availability(source)
    source = replace_checked(source, 'int pos_=0,decimate_=0,clock_=0,decimation_=4;',
                             'int pos_=0,decimate_=0,clock_=0,decimation_=4,analysisHop_=256;')
    source = replace_checked(source, 'void prepare(float sr){sr_=sr;decimation_=',
                             'void prepare(float sr,int analysisHop=256){analysisHop_=std::max(1,analysisHop);sr_=sr;decimation_=')
    source = replace_checked(source, 'if(++clock_>=256){clock_=0;analyse();}',
                             'if(++clock_>=analysisHop_){clock_=0;analyse();}')
    source = replace_checked(source, '    std::array<float,2> grainMix_{};',
        '''    std::array<float,2> grainMix_{};
    std::array<double,2> f400Period_{},f400Phase_{};
    std::array<int,2> f400Hold_{};
    std::array<bool,2> f400Voiced_{},f400PreviousVoiced_{},f400Seeded_{};
    double f400PeriodCoef_=1;
    int f400HoldFrames_=0;''')
    state = '''    void updateF400Tracking(int ch){
        const auto& tracker=grainTrackers_[ch];
        const bool previous=f400Voiced_[ch];
        if(tracker.voiced){
            const double target=sr_/std::max(65.f,tracker.hz);
            if(!previous)f400Period_[ch]=target;
            else f400Period_[ch]+=f400PeriodCoef_*(target-f400Period_[ch]);
            f400Hold_[ch]=f400HoldFrames_;
            f400Voiced_[ch]=true;
        }else if(f400Hold_[ch]>0){
            --f400Hold_[ch];f400Voiced_[ch]=true;
        }else f400Voiced_[ch]=false;
    }
    void pitchMarks(int ch){
        while(markCount_[ch]>0){
            const int oldest=(markIndex_[ch]+Marks-markCount_[ch])%Marks;
            if(marks_[ch][oldest].at>=clock_-History+2)break;
            --markCount_[ch];
        }
        const double period=f400Period_[ch];
        const bool onset=f400Voiced_[ch]&&!f400PreviousVoiced_[ch];
        f400PreviousVoiced_[ch]=f400Voiced_[ch];
        if(onset){markIndex_[ch]=0;markCount_[ch]=0;}
'''
    if row['clock_mode']=='peak':
        state += '''        if(!f400Voiced_[ch])return;
        const double previous=markCount_[ch]?marks_[ch][(markIndex_[ch]+Marks-1)%Marks].at:-1;
        if(previous>=0&&clock_<previous+period*1.3)return;
        const double start=previous>=0?previous+period*.7:clock_-period;
        const double end=previous>=0?previous+period*1.3:clock_-1;
        if(start<0||end>clock_||start<clock_-History+2)return;
        double bestAt=start;float best=-100;
        for(auto at=static_cast<std::int64_t>(std::ceil(start));at<=static_cast<std::int64_t>(end);++at){
            const float value=history_[ch][at%History];
            if(value>best){best=value;bestAt=static_cast<double>(at);}
        }
        addMark(ch,bestAt,period);
    }
'''
    else:
        state += '''        if(!f400Seeded_[ch]){
            if(!f400Voiced_[ch])return;
            const double start=clock_-period,end=clock_-1;
            if(start<0||start<clock_-History+2)return;
            double bestAt=start;float best=-100;
            for(auto at=static_cast<std::int64_t>(std::ceil(start));at<=static_cast<std::int64_t>(end);++at){
                const float value=history_[ch][at%History];
                if(value>best){best=value;bestAt=static_cast<double>(at);}
            }
            addMark(ch,bestAt,period);
            f400Phase_[ch]=(static_cast<double>(clock_)-bestAt)/period;
            if(f400Phase_[ch]>=1){
                f400Phase_[ch]-=1;
                addMark(ch,static_cast<double>(clock_)-f400Phase_[ch]*period,period);
            }
            f400Seeded_[ch]=true;return;
        }
        // Frequency integration continues during unvoiced gaps; only emission stops.
        f400Phase_[ch]+=1.0/period;
        const bool crossed=f400Phase_[ch]>=1;
        if(crossed)f400Phase_[ch]-=1;
        if(f400Voiced_[ch]&&crossed)
            addMark(ch,static_cast<double>(clock_)-f400Phase_[ch]*period,period);
    }
'''
    start = source.index('    void pitchMarks(int ch){')
    end = source.index('    bool grainAvailable(int ch,float ratio)const{', start)
    source = source[:start]+state+source[end:]
    source = replace_checked(source, 'for(auto& tracker:grainTrackers_)tracker.prepare(sr_);',
        f'''for(auto& tracker:grainTrackers_)tracker.prepare(sr_,{row['analysis_hop_decimated']});
        f400HoldFrames_=static_cast<int>(std::ceil({row['voiced_hold_ms']:.17g}*0.001*sr_));
        f400PeriodCoef_={'1.0' if row['period_tau_ms']==0 else '1.0-std::exp(-1.0/(0.015*sr_))'};''')
    source = replace_checked(source, 'clock_=0;markIndex_.fill(0);markCount_.fill(0);grainMix_.fill(0);',
        '''clock_=0;markIndex_.fill(0);markCount_.fill(0);grainMix_.fill(0);
        f400Period_.fill(sr_/220.);f400Phase_.fill(0);f400Hold_.fill(0);
        f400Voiced_.fill(false);f400PreviousVoiced_.fill(false);f400Seeded_.fill(false);''')
    source = replace_checked(source, '        pitchMarks(0);pitchMarks(1);',
                             '        updateF400Tracking(0);updateF400Tracking(1);\n        pitchMarks(0);pitchMarks(1);')
    source = replace_checked(source, '&&tracker.voiced&&sourceBounded&&markCount_[ch]>=3&&grainAvailableNow[ch];',
                             '&&f400Voiced_[ch]&&sourceBounded&&markCount_[ch]>=3&&grainAvailableNow[ch];')
    return source


def original_b088(source):
    """Reverse only the two explicit P001 advance edits; verify against frozen B088."""
    source = replace_checked(source, '+8.75*std::min(1.f,std::fabs(formant_))', '')
    return replace_checked(source, '*periodBound+2.f+8.75f;', '*periodBound+2.f;')


def generate(output, source=SOURCE):
    """Write80 projects and three separately named controls into a new directory."""
    source=Path(source).resolve(strict=True);before=bundle_hashes(source/'src')
    sealed=json.loads((ROOT/'evidence/formant-300/finalists-frozen.json').read_text())
    expected={Path(p).name:h for r in sealed['candidates'] if r['candidate_id']=='P001'
              for p,h in r['source_sha256'].items() if Path(p).parent.name=='src'}
    if before!=expected:raise ValueError('Parent source must be exact frozen P001')
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    parent=(source/'src/VoiceEngine.h').read_text();control_rows=[]
    engines={'B088-control':original_b088(parent),'P001-control':parent,
             'P001-availability-control':patch_availability(parent)}
    for declaration in controls():
        name=declaration['candidate_id'];engine=engines[name]
        project=output/name;shutil.copytree(source,project)
        (project/'src/VoiceEngine.h').write_text(engine)
        row={**declaration,'project_dir':str(project)};control_rows.append(row)
        write_json(project/'model-provenance.json',{'declaration':row,'protocol':PROTOCOL,
            'equations':{'meaning':declaration['control_kind']},'generator_sha256':sha256(__file__),
            'source_sha256':{'src/'+k:v for k,v in bundle_hashes(project/'src').items()},
            'manifest_sha256':sha256(project/'plugin.json'),'parent_source_sha256':before,
            'selection_data':'Control only; not development-eligible; no F400 reservation access.'})
    frozen=json.loads((ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
    expected_b={Path(p).name:h for r in frozen['candidates'] if r['candidate_id']=='B088' for p,h in r['source_sha256'].items()}
    if bundle_hashes(output/'B088-control/src')!=expected_b:
        raise ValueError('Reconstructed B088 is not source-exact')
    rows=grid()
    for row in rows:
        project=output/row['candidate_id'];shutil.copytree(source,project)
        (project/'src/VoiceEngine.h').write_text(patch_model(parent,row))
        row['project_dir']=str(project)
        write_json(project/'model-provenance.json',{'declaration':row,'protocol':PROTOCOL,
            'equations':EQUATIONS,'generator_sha256':sha256(__file__),
            'source_sha256':{'src/'+k:v for k,v in bundle_hashes(project/'src').items()},
            'manifest_sha256':sha256(project/'plugin.json'),'parent_source_sha256':before,
            'selection_data':'All F100/F200/F300 former reserved data are DEVELOPMENT; no F400 reservation access.',
            'limits':'Predeclared engineering hypotheses; no identified vendor mechanism, sonic identity, listening or hardware qualification.'})
    if before!=bundle_hashes(source/'src'):raise ValueError('Parent source changed')
    manifest={'protocol':PROTOCOL,'equations':EQUATIONS,'candidates':rows,'separate_controls':control_rows,
        'generator_sha256':sha256(__file__),'parent_source_sha256':before}
    write_json(output/'candidates.json',manifest);return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();generate(args.output)
