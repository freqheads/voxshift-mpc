from pathlib import Path
import contextlib,ctypes,importlib.util,json,shutil,sys,time
import numpy as np
ROOT=Path('/private/tmp/voxshift-formant-400');BASE=Path('/private/tmp/voxshift-f400-models-v2');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'comparison')]
from dsp_lab.provenance import sha256,bundle_hashes,write_json,toolchain
from dsp_lab.workspace import audio_workspace
from candidate_host import DEFAULTS,render
spec=importlib.util.spec_from_file_location('f400_002_sdk',ROOT/'scripts/build.py');sdk=importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
manifest=json.loads((BASE/'candidates.json').read_text());rows=manifest['candidates']+manifest['separate_controls']
before={str(Path(r['project_dir'])/'src'/name):digest for r in rows for name,digest in bundle_hashes(Path(r['project_dir'])/'src').items()}
report={'objective':'Own-source compile and bounded synthetic native support/state audit before any candidate ranking or F400 reservation access.',
 'generator_sha256':sha256(ROOT/'comparison/formant400_models.py'),'manifest_sha256':sha256(BASE/'candidates.json'),
 'dsp_lab':toolchain(),'compiled':[],'native_functional':[],'instrumented':[],'source_before':before,'script_sha256':sha256(__file__)}

def build(project,definitions,log_name='preflight-build.log'):
    definitions=[f'{k}={v}' for k,v in sorted(definitions.items())]
    argv=[str(project),'--target','native','--toolchain','gcc','--native-toolchain','system',*[x for d in definitions for x in ('--define',d)]]
    binary=project/'build/native/voxshift.dylib'
    with (project/log_name).open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        builder=sdk.Builder(sdk.parse_args(argv),str(project),sdk.load_manifest(str(project)))
        if not builder.build_native(str(binary)):raise RuntimeError('Native SDK build failed: '+str(project))
    return binary,argv

if '--instrumented-only' in sys.argv:
    report=json.loads((OUT/'preflight-v1-export-hidden.json').read_text())
    report['instrumented_harness_recovery']={'reason':'SDK hidden visibility omitted the audit export; no instrumented probe had run. Added explicit default visibility; reused83successfulnativebuilds/84functionalrenders unchanged.', 'original_script_sha256':sha256(OUT/'preflight-v1-export-hidden.py'),'original_log_sha256':sha256(OUT/'preflight-v1-export-hidden.log'),'resume_script_sha256':sha256(__file__)}
    chosen=[r for r in rows if r['candidate_id'] in ('R005','R044','R045','R084')]
else:
    for row in rows:
        binary,argv=build(Path(row['project_dir']),row['definitions'])
        report['compiled'].append({'id':row['candidate_id'],'binary':str(binary),'sha256':sha256(binary),'build_argv':argv})
        write_json(OUT/'preflight.json',report)
        print('compiled',row['candidate_id'],flush=True)

    chosen=[r for r in rows if r['candidate_id'] in ('R005','R044','R045','R084','B088-control','P001-control','P001-availability-control')]
    rate=48000;frames=60000;t=np.arange(frames,dtype=np.float64)/rate
    noise=np.random.default_rng(400002).normal(0,.07,(frames,2)).astype('float32')
    tone=np.column_stack((.15*np.sin(2*np.pi*220*t),.12*np.sin(2*np.pi*331*t))).astype('float32');tone[:12000]=0;tone[-12000:]=0
    silence=np.zeros((frames,2),np.float32)
    impulse=silence.copy();impulse[12000]=(.125,-.25)
    inputs={'noise':noise,'tone':tone,'silence':silence,'impulse':impulse}
    with audio_workspace():
        reference={}
        p001=BASE/'P001-control/build/native/voxshift.dylib'
        for stimulus,x in inputs.items():reference[stimulus]=render(p001,x,rate,128,DEFAULTS)[0]
        for row in chosen:
            binary=Path(row['project_dir'])/'build/native/voxshift.dylib'
            for stimulus,x in inputs.items():
                for formant in (0,-12,12):
                    y,m=render(binary,x,rate,128,{**DEFAULTS,'Formant':formant})
                    item={'id':row['candidate_id'],'stimulus':stimulus,'formant':formant,'finite':bool(np.isfinite(y).all()),'peak':float(np.max(np.abs(y))),
                     'reported_latency_samples':m['reported_latency_samples']}
                    if formant==0:item['neutral_byte_equal_P001']=bool(np.array_equal(y,reference[stimulus]))
                    report['native_functional'].append(item)
            print('native functional',row['candidate_id'],flush=True)
            write_json(OUT/'preflight.json',report)


# Instrumented copies expose own Engine fields and count actual used stencils.
# They are not scored candidates; exact unchanged binaries above are tested separately.
AUDIT='''
extern "C" __attribute__((visibility("default"))) int f400_audit(int profile,float formant,double* out){
    vox::Engine e;e.prepare(48000);vox::Controls c;c.formant=formant;e.reset(c);
    double phase=0,peak=0;std::uint32_t rng=400002;long nonfinite=0,badPhase=0;
    const int count=240000;
    for(int frame=0;frame<count;++frame){
        const double time=frame/48000.;float x=0;
        if(profile==0){
            const bool active=(frame>=12000&&frame<48000)||(frame>=72000&&frame<120000)||(frame>=192000);
            const double f=frame<48000?125:frame<120000?500:250;
            phase+=2*vox::pi*f/48000;
            if(active)x=.12f*std::sin(phase)+.04f*std::sin(2*phase+.3);
        }else if(profile==1){
            const double f=65+935*(.5+.5*std::sin(time*1.7));phase+=2*vox::pi*f/48000;
            x=.12f*std::sin(phase)+.03f*std::sin(3*phase);
        }else if(profile==2){
            rng=1664525u*rng+1013904223u;
            if(frame%48000<30000)x=((rng>>8)/16777216.f-.5f)*.15f;
        }
        float left=0,right=0;e.tick(x,-x,left,right,c);
        if(!std::isfinite(left)||!std::isfinite(right))++nonfinite;
        peak=std::max(peak,static_cast<double>(std::max(std::fabs(left),std::fabs(right))));
        for(int ch=0;ch<2;++ch)if(!(e.f400Phase_[ch]>=0&&e.f400Phase_[ch]<1))++badPhase;
    }
    out[0]=e.auditBlend_;out[1]=e.auditEmpty_;out[2]=e.auditInvalid_;out[3]=e.auditStencils_;
    out[4]=nonfinite;out[5]=badPhase;out[6]=peak;
    return 0;
}
'''

for row in [r for r in chosen if r['candidate_id'].startswith('R')]:
    project=OUT/('instrumented-v2-'+row['candidate_id']);shutil.copytree(Path(row['project_dir'])/'src',project/'src');shutil.copy2(Path(row['project_dir'])/'plugin.json',project/'plugin.json')
    header=project/'src/VoiceEngine.h';source=header.read_text();source=source.replace('class Engine {','class Engine {\npublic:\n    long auditBlend_=0,auditEmpty_=0,auditInvalid_=0,auditStencils_=0;',1)
    old='if(grainAvailableNow[ch]&&grainMix_[ch]>1.e-7f)wet+=(grainSample(ch,ratio)-wet)*grainMix_[ch];'
    new='''if(grainAvailableNow[ch]&&grainMix_[ch]>1.e-7f){
                ++auditBlend_;bool found=false;
                const double delayed=static_cast<double>(clock_)-N;
                for(int j=0;j<markCount_[ch];++j){
                    const auto& m=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+j)%Marks];
                    const double distance=delayed-m.at;
                    if(std::fabs(ratio*distance/m.period)>=1)continue;
                    found=true;++auditStencils_;
                    const double q=m.at+ratio*distance+(ratio-1)*m.period+8.75*std::min(1.f,std::fabs(formant_));
                    const auto index=static_cast<std::int64_t>(std::floor(q));
                    if(!(index>=1&&index+2<=clock_&&index-1>=clock_-History+2))++auditInvalid_;
                }
                if(!found)++auditEmpty_;
                wet+=(grainSample(ch,ratio)-wet)*grainMix_[ch];
            }'''
    assert source.count(old)==1;header.write_text(source.replace(old,new))
    cpp=project/'src/VoxShift.cpp';cpp.write_text(cpp.read_text()+AUDIT)
    binary,argv=build(project,row['definitions'],'audit-build.log');lib=ctypes.CDLL(str(binary));fn=lib.f400_audit
    fn.argtypes=[ctypes.c_int,ctypes.c_float,ctypes.POINTER(ctypes.c_double)];fn.restype=ctypes.c_int
    for profile in range(4):
        for formant in (-12,12):
            out=(ctypes.c_double*7)();assert fn(profile,formant,out)==0
            report['instrumented'].append({'id':row['candidate_id'],'profile':profile,'formant':formant,
                'blends':int(out[0]),'empty_blends':int(out[1]),'invalid_blended_stencils':int(out[2]),'valid_stencils':int(out[3]),
                'nonfinite_frames':int(out[4]),'invalid_phase_frames':int(out[5]),'peak':out[6],
                'instrumented_source_sha256':bundle_hashes(project/'src'),'instrumented_binary_sha256':sha256(binary),'build_argv':argv})
    print('instrumented',row['candidate_id'],flush=True);write_json(OUT/'preflight.json',report)

after={p:sha256(p) for p in before};report['all_sources_unchanged']=after==before
report['pass']=(len(report['compiled'])==83 and all(r['finite'] and r.get('neutral_byte_equal_P001',True) for r in report['native_functional'])
    and all(r['empty_blends']==r['invalid_blended_stencils']==r['nonfinite_frames']==r['invalid_phase_frames']==0 for r in report['instrumented']) and report['all_sources_unchanged'])
report['limits']='Instrumented own-engine counters use declared synthetic signals; not vendor mechanism, reference fidelity, listening, hardware or universal functional qualification. No F400 reserved access.'
write_json(OUT/'preflight.json',report);print('PASS',report['pass'],flush=True)
