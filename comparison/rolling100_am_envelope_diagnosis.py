"""Plugin-specific AM/envelope identification experiment, never a renderer upgrade."""
from pathlib import Path
import argparse, json, math, os, shutil, subprocess, sys
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.metrics import harmonic_levels, harmonic_trajectory_projection, rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[1]
from rolling100_development import fixtures
from realtime_validation import capture, digest, resonances
from rolling100_candidate_grid import pitch
OUT=None
BASE=None
OLD=None
STUDY=None
DATA=fixtures()
CASE_AM=[('am110',p,f) for p in [-12,12] for f in [-12,0,12]]
CASE_STATIC=[('steady220',p,f) for p,f in [[-12,0],[-12,12],[0,-12],[0,12],[12,-12],[12,0]]]
VARIANTS={'baseline':CASE_AM+CASE_STATIC,
          'r4Envelope':CASE_STATIC,'broadEnvelope':CASE_STATIC,
          'knownEnvelopeOracle':CASE_STATIC,
          'knownAmOracle':CASE_AM,'pastCycleAmDetrend':CASE_AM}
YIN={'fmin':25.,'fmax':2200.,'threshold':.15,'rms_floor':1e-6,'channel':0}
WINDOWS=[[19200,26880],[33600,41280]]
DETAIL_COLUMNS=['frame','input','source_model','target_model','gain','voiced_weight',
 'source_c1_real','source_c1_imag','target_c1_real','target_c1_imag','source_hz',
 'source_phase_delta_beta','source_phase_kappa','source_phase_qualified','source_phase_failures',
 'source_phase_missing','generation','capture_sample','phase_offset','target_offset','blend']

DETAIL=r'''
namespace vox {
struct RealtimeEngineTestAccess {
 static std::array<double,21> details(RealtimeEngine& e,int frame,double input){
  const auto& a=e.generations_[std::size_t(e.previous_)];
  const auto& b=e.generations_[std::size_t(e.current_)];
  const auto& o=e.observation_;const double w=o.tableBlendWeight;
  const double oldS=e.tableSample(a,0,e.inputPhase_,false),newS=e.tableSample(b,0,e.inputPhase_,false);
  const double oldT=e.tableSample(a,0,e.outputPhase_,true),newT=e.tableSample(b,0,e.outputPhase_,true);
  CyclePhasePolicy::StereoC1 s{},t{};
  CyclePhasePolicy::audible({a.sourceC1,a.phaseOffset,a.valid},{b.sourceC1,b.phaseOffset,b.valid},w,s);
  CyclePhasePolicy::audible({a.targetC1,a.targetPhaseOffset,a.valid},{b.targetC1,b.targetPhaseOffset,b.valid},w,t);
  s.coefficient[0]*=std::polar(1.,CyclePhasePolicy::tau*e.inputPhase_);
  t.coefficient[0]*=std::polar(1.,CyclePhasePolicy::tau*e.outputPhase_);
  return {{double(frame),input,oldS+(newS-oldS)*w,oldT+(newT-oldT)*w,e.channels_[0].modelGain,e.voicedWeight_,
   s.coefficient[0].real(),s.coefficient[0].imag(),t.coefficient[0].real(),t.coefficient[0].imag(),o.sourceHz,
   o.sourcePhaseDeltaBetaCycles,o.sourcePhaseLogicalKappaCycles,double(o.sourcePhaseQualified),double(o.sourcePhaseFailures),
   double(o.sourcePhaseMissingFundamental),double(b.id),double(b.captureSample),b.phaseOffset,b.targetPhaseOffset,w}};
 }
 static void spectrum(RealtimeEngine& e,const char* path){
  FILE* f=std::fopen(path,"w");if(!f)return;
  const auto& g=e.generations_[std::size_t(e.current_)];const auto& m=g.channel[0];
  std::fprintf(f,"{\"source_hz\":%.17g,\"P\":%.17g,\"F\":%.17g,\"capture\":%llu,\"rows\":[",g.sourceHz,g.pitchRatio,g.formantRatio,(unsigned long long)g.captureSample);
  for(int h=1;h<=std::min(g.maximumHarmonic,100);++h){
   std::complex<double> value{};m.envelope.targetCoefficient(m.spectrum[h],h,g.pitchRatio,g.formantRatio,value);
   std::fprintf(f,"%s[%d,%.17g,%.17g,%.17g,%.17g]",h==1?"":",",h,std::abs(m.spectrum[h]),std::exp(m.envelope.logEnvelope(h)),std::exp(m.envelope.logEnvelope(h*g.pitchRatio/g.formantRatio)),std::abs(value));
  }
  std::fprintf(f,"]}\n");std::fclose(f);
 }
};
}
'''

def frozen_sources():
    probe=(BASE/'rolling100_050_candidate_probe.cpp').read_text()
    probe='#define VOXSHIFT_REALTIME_TEST_ACCESS 1\n'+probe
    probe=probe.replace('int main(int argc,char** argv){',DETAIL+'\nint main(int argc,char** argv){')
    probe=probe.replace('ObservationRow previous{};', 'std::vector<std::array<double,21>> details;details.reserve(frames);\n    ObservationRow previous{};')
    probe=probe.replace('const auto s=engine.stems();','''const auto s=engine.stems();
        details.push_back(vox::RealtimeEngineTestAccess::details(engine,i,left));
        if(i==24000)vox::RealtimeEngineTestAccess::spectrum(engine,(std::string(argv[7])+".spectrum.json").c_str());''')
    probe=probe.replace('if(!save(argv[6],stems)||!save(argv[7],observations))return 8;',
        'if(!save(argv[6],stems)||!save(argv[7],observations)||!save((std::string(argv[7])+".details").c_str(),details))return 8;')
    source=(BASE/'source/LowLatencyVoiceEngine.h').read_text()
    anchor='''const double value=historySample(channel,generation.start+period*i/n);
                model.source[std::size_t(i)]=value;'''
    assert source.count(anchor)==1
    table_anchor='''auto& model=generation.channel[std::size_t(channel)];
            for(int i=0;i<n;++i){'''
    assert source.count(table_anchor)==1
    for variant in VARIANTS:
        target=OUT/'freeze001'/variant
        shutil.copytree(BASE/'source',target)
        text=source;cpp=probe
        if variant in ('sourceOriginsOnly','audibleC1Locked'):
            cpp=cpp.replace('settings.scaleSourcePhaseResiduals=true;', 'settings.scaleSourcePhaseResiduals=false;')
            # Collect inactive C1 only in the test build, never use it for audio.
            text=text.replace('if(residualPhaseEnabled()){\n                generation.sourceC1.coefficient', 'if(true){\n                generation.sourceC1.coefficient')
        if variant=='sourceOriginsOnly':
            cpp=cpp.replace('settings.stabilizeTargetPhase=true;', 'settings.stabilizeTargetPhase=false;')
        if variant=='r4Envelope':cpp=cpp.replace('CycleEnvelopeProfile::vocal180Hz2F0','CycleEnvelopeProfile::r4SignificantLines')
        if variant=='broadEnvelope':cpp=cpp.replace('CycleEnvelopeProfile::vocal180Hz2F0','CycleEnvelopeProfile::vocal300Hz3F0')
        if variant=='knownAmOracle':
            code='''const double at=std::clamp((generation.start+period*i/n)/rate_-.1,0.,.9);
                const double amplitude=.65+.35*std::sin(2.*double(pi)*5.*at);
                const double value=historySample(channel,generation.start+period*i/n)/amplitude;
                model.source[std::size_t(i)]=value;'''
            text=text.replace(anchor,code)
        if variant=='pastCycleAmDetrend':
            pre='''auto& model=generation.channel[std::size_t(channel)];
            double numerator=0.,denominator=0.;
            bool haveTwo=clock_>std::uint64_t(std::ceil(2.*period))+HistoryGuard+Sinc::rightSupport+2;
            if(haveTwo)for(int i=0;i<n;++i){
                const double recent=historySample(channel,generation.start+period*i/n);
                const double older=historySample(channel,generation.start-period+period*i/n);
                numerator+=recent*older;denominator+=older*older;
            }
            const double ratio=denominator>1.e-12?std::clamp(numerator/denominator,.25,4.):1.;
            const double logRatio=std::log(ratio);
            for(int i=0;i<n;++i){'''
            text=text.replace(table_anchor,pre)
            code='''const double value=historySample(channel,generation.start+period*i/n)*std::exp(-logRatio*(double(i)/n-.5));
                model.source[std::size_t(i)]=value;'''
            text=text.replace(anchor,code)
        if variant=='knownEnvelopeOracle':
            old='''}else if(!model.envelope.targetCoefficient(model.spectrum[std::size_t(h)],h,P,F,value))return false;'''
            new='''}else {
                    const auto E=[](double v){return .03*std::exp(-v/9000.)+std::exp(-.5*std::pow((v-800.)/180.,2.))+.7*std::exp(-.5*std::pow((v-1600.)/240.,2.))+.5*std::exp(-.5*std::pow((v-3200.)/360.,2.));};
                    value=model.spectrum[std::size_t(h)]*(E(h*hz_*P/F)/E(h*hz_));
                }'''
            assert old in text;text=text.replace(old,new)
        (target/'LowLatencyVoiceEngine.h').write_text(text)
        (target/'probe.cpp').write_text(cpp)

def odd_stats(audio,f0,first=19200,last=40800):
    levels=np.asarray(harmonic_levels(audio,f0,48000,start_frame=first,stop_frame=last,max_harmonics=72))
    odd=float(sum(10**(levels[::2]/10)/2));power=float(rms(audio[first:last]))**2
    return {'source_odd_mean_square':odd,'rms_squared':power,'odd_relative_own_rms_db':float(10*np.log10(max(odd,1e-30)/max(power,1e-30)))}

def measures(audio,stems,details,name,p,f):
    expected=110 if name=='am110' else 220
    result={'pitch':[], 'formants':None,'stems':{}}
    for a,b in WINDOWS:
        r=pitch(audio,a,b,YIN);r['error_cents']=None if r['frequency_hz'] is None else float(1200*np.log2(r['frequency_hz']/(expected*2**(p/12))))
        result['pitch'].append(r)
    ob=pitch(audio,19200,40800,YIN)
    result['formants']=resonances(audio,ob['frequency_hz'],19200,40800)
    result['formants']['errors_st']=[float(12*np.log2(c/t)) for c,t in zip(result['formants']['centers_hz'],np.asarray([800,1600,3200])*2**(f/12))]
    if stems is not None:
        wetPower=float(rms(stems[19200:40800,4:6]))**2
        for label,a,b in [('periodic',0,2),('innovation',2,4),('wet',4,6),('input',6,8)]:
            r=odd_stats(stems[:,a:b],expected);r['source_odd_relative_wet_rms_db']=float(10*np.log10(max(r['source_odd_mean_square'],1e-30)/max(wetPower,1e-30)));result['stems'][label]=r
    if details is not None:
        x=details;sel=(x[:,0]>=19200)&(x[:,0]<40800)
        phase=x[:,0]/48000*expected
        for label,a,b,P in [('source',6,7,1),('target',8,9,2**(p/12))]:
            z=x[:,a]+1j*x[:,b];keep=sel&(abs(z)>1e-8)
            e=np.unwrap(np.angle(z[keep]))/(2*np.pi)-P*phase[keep];e-=e[0]
            result[label+'_C1_changing_phase_error']={'min':float(e.min()),'max':float(e.max()),'range':float(np.ptp(e)), 'scope':'internal C1 diagnosis, not independent finaloutput pitch'}
        g=x[:,4]*x[:,5];pred=g*x[:,2];innov=x[:,1]-pred
        result['prediction']={'input_rms':float(rms(x[sel,1])),'innovation_rms_double':float(rms(innov[sel])),'innovation_relative_input_db':float(20*np.log10(max(rms(innov[sel]),1e-30)/rms(x[sel,1]))),'gain_min':float(x[sel,4].min()),'gain_max':float(x[sel,4].max()),'phase_failures_terminal':float(x[-1,14])}
    return result

def main():
    global OUT,BASE,OLD,VARIANTS,STUDY
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-freeze',type=Path,required=True,
                        help='Original050 freeze directory with source/ and its frozen probe')
    parser.add_argument('--candidate-report',type=Path,required=True,
                        help='Original050 complete summary for baseline exact-byte checks')
    parser.add_argument('--output',type=Path,required=True,help='Fresh absolute study directory')
    parser.add_argument('--study',choices=('identification','phase'),required=True)
    args=parser.parse_args()
    OUT=args.output.resolve();BASE=args.candidate_freeze.resolve();STUDY=args.study
    OLD=json.loads(args.candidate_report.read_text())
    baseFreeze=json.loads((BASE/'freeze.json').read_text())
    if sha256(BASE/'source/LowLatencyVoiceEngine.h')!='1ef014b253a57a70aea909fbbb4cb44fb7e4b9c946358e100396bf61f7e7b269':
        raise ValueError('Expected frozen046 engine; a changed source needs another study policy')
    if {k:digest(v['audio']) for k,v in DATA.items()}!={k:v['sha256'] for k,v in baseFreeze['fixtures'].items()}:
        raise ValueError('Fixture bytes differ from050 freeze')
    if STUDY=='phase':VARIANTS={'baseline':CASE_AM,'sourceOriginsOnly':CASE_AM,'audibleC1Locked':CASE_AM}
    OUT.mkdir(parents=True,exist_ok=False)
    freezeDir=OUT/'freeze001';freezeDir.mkdir(exist_ok=False)
    assert toolchain()['source_commit']=='efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
    frozen_sources()
    policy={'study':STUDY,'candidate_freeze_sha256':sha256(BASE/'freeze.json'),'candidate_report_sha256':sha256(args.candidate_report),'objective':'Causal diagnosis only: source-cycle AM contamination and smoothed-envelope underwhitening; input/sourceoracle controls explicitly not production algorithms.',
      'phase_only_controls':'baseline true/true, sourceOriginsOnly false/false, audibleC1Locked true/false for stabilizeTargetPhase/scaleSourcePhaseResiduals, all other settings equal.','source_header_sha256':sha256(BASE/'source/LowLatencyVoiceEngine.h'),'profiles_cases':VARIANTS,'yin':YIN,'windows':WINDOWS,'thresholds_unchanged':{'pitch_cents':25,'formants_st':1,'source_odd_leak_dBr':-30},'detail_columns':DETAIL_COLUMNS,
      'knownAmOracle':'Divide only captured cycle samples by the exact fixture AM envelope at observed source sample time. Oracle knows analytic fixture, never a valid production fix. Actual raw signal, tracker and gain estimator unchanged.',
      'pastCycleAmDetrend':'Estimate scalar corresponding-cycle ratio via chronological recent·older / older·older, clamp .25..4 before log, remove its exponential slope within captured cycle. Adds one rawsource period to model evidence. No output fitting, limiter or output queue; prototype counters do not include expanded support.',
      'knownEnvelopeOracle':'Use exact known fixture generating Gaussian envelope ratio E(h*sourceHz*P/F)/E(h*sourceHz); not an implementable unknownvoice identifier.',
      'controls':'Constant-AM ideal and exact same-AM ideal harmonic targets for first and second original analysis windows. Also take original rendered steady110 output and multiply only this controlled oracle by known AM(t), no gain fitting or alignment.',
      'frozen_files':{str(p.relative_to(freezeDir)):sha256(p) for p in freezeDir.rglob('*') if p.is_file()},'fixtures':{k:digest(v['audio']) for k,v in DATA.items()},'runner_sha256':sha256(__file__),'dsp_lab':toolchain()}
    write_json(freezeDir/'freeze.json',policy)
    report={'policy_sha256':sha256(freezeDir/'freeze.json'),'scope':'Diagnostic only; no thresholds/defaults/sourcefixtures modified, no production/native/listening/latency qualification.','runs':{},'controls':{}}
    out=OUT/'run001';out.mkdir(exist_ok=False)
    t=time_axis(48000,57600);am=.65+.35*tone(np.clip(t-.1,0,.9),5.)
    for p in [-12,12]:
        h=__import__('realtime_validation').harmonic
        ideal,_=h(110*2**(p/12),p,57600)
        sameAm=ideal*am[:,None]
        report['controls']['sameAmIdealP'+str(p)]=measures(sameAm,None,None,'am110',p,p)
    write_json(out/'summary.json',report)
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip());include=get_include()
    with audio_workspace() as workspace:
      scratch=Path(workspace)
      for variant,cases in VARIANTS.items():
        src=freezeDir/variant;run=out/variant;run.mkdir()
        binary=run/'probe';cmd=['c++','-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections','-isystem',str(sdk/'usr/include/c++/v1'),'-I'+str(src),'-I'+str(include),str(src/'probe.cpp'),'-o',str(binary)]
        built=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
        (run/'compile.log').write_text(built.stdout+built.stderr)
        if built.returncode:raise RuntimeError(built.stderr)
        report['runs'][variant]={'build_argv':cmd,'binary_sha256':sha256(binary),'cases':[]}
        for name,p,f in cases:
          tag=f'{name}-p{p:+d}f{f:+d}'
          audio,stems,rows,meta=capture(binary,scratch,run/'observations',tag,DATA[name]['audio'],p,f)
          # Existing capture semantics place observation scratch at this exact metadata argv.
          detailedPath=Path(meta['command'][7]+'.details')
          details=np.fromfile(detailedPath,dtype=np.float64).reshape(-1,len(DETAIL_COLUMNS))
          snapPath=Path(meta['command'][7]+'.spectrum.json')
          snap=json.loads(snapPath.read_text())
          original=next(c for c in OLD['cases'] if c['id']==tag)
          equal={key:meta[key]==original['metadata'][key] for key in ['audio_sha256','stems_sha256','observations_sha256']}
          if variant=='baseline' and not all(equal.values()):raise RuntimeError(f'Instrumentation changed {tag}: {equal}')
          # The accessor must reconstruct exactly the pre-narrowing innovation.
          pred=(details[:,4]*details[:,5])*details[:,2]
          narrowed=(details[:,1]-pred).astype(np.float32)
          if not np.array_equal(narrowed,stems[:,2]):raise RuntimeError('Source model accessor mismatches innovation')
          result={'id':tag,'metadata':meta,'baseline_byte_checks':equal if variant=='baseline' else None,'detail_sha256':sha256(detailedPath),'spectrum':snap,'metrics':measures(audio,stems,details,name,p,f)}
          if name=='am110' and p==f and variant=='baseline':
            steady,ss,rr,mm=capture(binary,scratch,run/'observations',tag+'-steady-control',DATA['steady110']['audio'],p,f)
            control=steady*am[:,None]
            fake=np.zeros_like(ss);fake[:,4:6]=control
            result['steadyRenderTimesKnownAmControl']=measures(control,fake,None,'am110',p,f)
          report['runs'][variant]['cases'].append(result)
          write_json(out/'summary.json',report)
          print(variant,tag,flush=True)
    report['frozen_sources_unchanged']=policy['frozen_files']=={str(p.relative_to(freezeDir)):sha256(p) for p in freezeDir.rglob('*') if p.is_file() and p.name!='freeze.json'}
    report['status']='complete_diagnostic_only'
    write_json(out/'summary.json',report)
    print(out/'summary.json')
if __name__=='__main__':main()
