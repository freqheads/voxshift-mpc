from pathlib import Path
import contextlib,ctypes,importlib.util,json,shutil,sys
import numpy as np
ROOT=Path('/private/tmp/voxshift-formant-400');BASE=Path('/private/tmp/voxshift-f400-adaptive-models-v1');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'comparison')]
from dsp_lab.provenance import sha256,bundle_hashes,write_json,toolchain
from dsp_lab.workspace import audio_workspace
from candidate_host import DEFAULTS,render
import formant400_adaptive_models as models
spec=importlib.util.spec_from_file_location('f400_S_sdk',ROOT/'scripts/build.py');sdk=importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
manifest=json.loads((BASE/'candidates.json').read_text());rows=sorted(manifest['candidates']+manifest['separate_controls'],key=lambda r:r['candidate_id'])
before={str(Path(r['project_dir'])/'src'/name):digest for r in rows for name,digest in bundle_hashes(Path(r['project_dir'])/'src').items()}
report={'objective':'S pre-score SDK compile, bounded finite/neutral and reset-zero native-state tests. No154case S evaluation or F400 private access.',
 'generator_sha256':sha256(models.__file__),'manifest_sha256':sha256(BASE/'candidates.json'),'dsp_lab':toolchain(),
 'script_sha256':sha256(__file__),'compiled':[],'native_functional':[],'reset_zero_native':[],'source_before':before}

def build(project,definitions):
    definitions=[f'{k}={v}' for k,v in sorted(definitions.items())]
    argv=[str(project),'--target','native','--toolchain','gcc','--native-toolchain','system',*[x for d in definitions for x in ('--define',d)]]
    binary=project/'build/native/voxshift.dylib'
    with (project/'native-preflight.log').open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        builder=sdk.Builder(sdk.parse_args(argv),str(project),sdk.load_manifest(str(project)))
        if not builder.build_native(str(binary)):raise RuntimeError('SDK native compile failed')
    return binary,argv

for row in rows:
    binary,argv=build(Path(row['project_dir']),row['definitions'])
    report['compiled'].append({'id':row['candidate_id'],'binary':str(binary),'sha256':sha256(binary),'build_argv':argv,'reuse_only':row['reuse_only']})
    print('compiled',row['candidate_id'],flush=True);write_json(OUT/'preflight.json',report)

rate=48000;frames=48000;t=np.arange(frames)/rate
silence=np.zeros((frames,2),'float32');impulse=silence.copy();impulse[12000]=(.125,-.25)
tone=np.column_stack((.12*np.sin(2*np.pi*250*t)+.03*np.sin(2*np.pi*500*t),.10*np.sin(2*np.pi*311*t))).astype('float32');tone[:12000]=0;tone[-12000:]=0
inputs={'silence':silence,'impulse':impulse,'harmonics':tone}
reference_binary=Path('/private/tmp/voxshift-f300-peak-candidates/P001/project/build/native/voxshift.dylib')
with audio_workspace():
    reference={name:render(reference_binary,x,rate,128,DEFAULTS)[0] for name,x in inputs.items()}
    for row in rows:
        for stimulus,x in inputs.items():
            for formant in (0,-12,12):
                y,m=render(Path(row['project_dir'])/'build/native/voxshift.dylib',x,rate,128,{**DEFAULTS,'Formant':formant})
                item={'id':row['candidate_id'],'reuse_only':row['reuse_only'],'stimulus':stimulus,'formant':formant,
                    'finite':bool(np.isfinite(y).all()),'peak':float(np.max(np.abs(y))),'reported_latency_samples':m['reported_latency_samples']}
                if formant==0:item['neutral_byte_equal_P001']=bool(np.array_equal(y,reference[stimulus]))
                report['native_functional'].append(item)
        print('native functional',row['candidate_id'],flush=True);write_json(OUT/'preflight.json',report)

AUDIT='''
extern "C" __attribute__((visibility("default"))) int f400_s_audit(float formant,double* out){
    vox::Engine e;e.prepare(48000);vox::Controls c;c.formant=formant;e.reset(c);
    long badRecurrence=0,badInitial=0,badCrossing=0,badUnvoicedEmission=0,nonfinite=0;
    long preVoice=0,unvoicedAfter=0,acquisitions=0,emitted=0;double peak=0,phase=0;
    bool everVoiced=false,previousVoiced=false;
    for(int frame=0;frame<240000;++frame){
        const bool active=(frame>=12000&&frame<60000)||(frame>=120000&&frame<168000)||(frame>=210000);
        const double frequency=frame<60000?250:frame<168000?430:180;
        phase+=2*vox::pi*frequency/48000;
        const float x=active?.12f*std::sin(phase)+.04f*std::sin(2*phase+.1):0;
        const double oldPhase[2]={e.f400Phase_[0],e.f400Phase_[1]};
        const int oldIndex[2]={e.markIndex_[0],e.markIndex_[1]};
        float left=0,right=0;e.tick(x,-x,left,right,c);
        if(!std::isfinite(left)||!std::isfinite(right))++nonfinite;
        peak=std::max(peak,static_cast<double>(std::max(std::fabs(left),std::fabs(right))));
        if(e.f400Voiced_[0]&&!previousVoiced)++acquisitions;
        previousVoiced=e.f400Voiced_[0];
        if(e.f400Voiced_[0])everVoiced=true;
        if(!everVoiced)++preVoice;else if(!e.f400Voiced_[0])++unvoicedAfter;
        for(int ch=0;ch<2;++ch){
            double expected=oldPhase[ch]+1.0/e.f400Period_[ch];const bool crossed=expected>=1;
            if(crossed)expected-=1;
            if(std::fabs(expected-e.f400Phase_[ch])>1.e-12)++badRecurrence;
            if(frame==0&&std::fabs(e.f400Phase_[ch]-220./48000)>1.e-12)++badInitial;
            if(!e.f400Voiced_[ch]&&e.markIndex_[ch]!=oldIndex[ch])++badUnvoicedEmission;
            if(e.f400Voiced_[ch]&&crossed){
                ++emitted;const auto& mark=e.marks_[ch][(e.markIndex_[ch]+e.Marks-1)%e.Marks];
                const double at=frame-expected*e.f400Period_[ch];
                if(std::fabs(mark.at-at)>1.e-8||mark.at>frame+1.e-9||mark.at<frame-1-1.e-9)++badCrossing;
            }
        }
    }
    out[0]=badRecurrence;out[1]=badInitial;out[2]=badCrossing;out[3]=badUnvoicedEmission;
    out[4]=nonfinite;out[5]=preVoice;out[6]=unvoicedAfter;out[7]=acquisitions;out[8]=emitted;out[9]=peak;
    return 0;
}
'''

for row in [r for r in rows if r['initial_phase']=='reset_zero']:
    original=Path(row['project_dir']);project=OUT/('instrumented-'+row['candidate_id'])
    shutil.copytree(original/'src',project/'src');shutil.copy2(original/'plugin.json',project/'plugin.json')
    header=project/'src/VoiceEngine.h';header.write_text(header.read_text().replace('class Engine {','class Engine {\npublic:',1))
    cpp=project/'src/VoxShift.cpp';cpp.write_text(cpp.read_text()+AUDIT)
    binary,argv=build(project,row['definitions']);lib=ctypes.CDLL(str(binary));fn=lib.f400_s_audit
    fn.argtypes=[ctypes.c_float,ctypes.POINTER(ctypes.c_double)];fn.restype=ctypes.c_int
    for formant in (-12,12):
        result=(ctypes.c_double*10)();assert fn(formant,result)==0
        names=('bad_recurrence','bad_initial_phase','bad_fractional_crossing','unvoiced_emissions','nonfinite_frames',
            'preacquisition_frames','inactive_gap_frames','acquisitions','emitted_marks','peak')
        report['reset_zero_native'].append({'id':row['candidate_id'],'formant':formant,
            **{name:(float(result[i]) if name=='peak' else int(result[i])) for i,name in enumerate(names)},
            'instrumented_source_sha256':bundle_hashes(project/'src'),'instrumented_binary_sha256':sha256(binary),'build_argv':argv})
    print('reset-zero native',row['candidate_id'],flush=True);write_json(OUT/'preflight.json',report)

report['all_sources_unchanged']=all(sha256(p)==h for p,h in before.items())
report['pass']=(len(report['compiled'])==30 and len(report['native_functional'])==270 and len(report['reset_zero_native'])==12
    and all(r['finite'] and r.get('neutral_byte_equal_P001',True) for r in report['native_functional'])
    and all(all(r[k]==0 for k in ('bad_recurrence','bad_initial_phase','bad_fractional_crossing','unvoiced_emissions','nonfinite_frames'))
        and r['preacquisition_frames']>0 and r['inactive_gap_frames']>0 and r['acquisitions']>=3 and r['emitted_marks']>0 for r in report['reset_zero_native'])
    and report['all_sources_unchanged'])
report['limits']='Short synthetic engineering checks only. Four exact controls are compiled/rendered only for these bounded native checks, never independent154case fidelity runs; scored control evidence must reuse R archives. No F400 private access.'
write_json(OUT/'preflight.json',report);print('PASS',report['pass'],flush=True)
