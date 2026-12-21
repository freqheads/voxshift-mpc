#!/usr/bin/env python3
"""F500 own-source observational hooks and predeclared native diagnostic recipes.

No vendor inspection. Existing085 instrumentation is reused in observational
mode0 only. Original DSP expressions remain byte-identical; static output must
match the retained ordinary75 matrix before any telemetry claim is accepted.
"""
import sys
sys.dont_write_bytecode=True
import argparse
import contextlib
import ctypes as C
import importlib.util
import json
import math
from pathlib import Path
import shutil
import traceback

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import band_energy_db, harmonic_components, harmonic_levels, rms
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import bundle_hashes,sha256,write_json
from dsp_lab.signals import linear_fade,normal_noise,stereo,time_axis,tone
from dsp_lab.workspace import audio_workspace
import native75
from engineering_support import checked

HERE=Path(__file__).resolve().parent
ROOT=native75.ROOT
BASE=Path('/private/tmp/voxshift-f500-agent085/audit_v2_settled.py')
BASE_SHA='4e451732fc07ad8b7736ad75dce8594f1f85a13dae4ed2e6e95d3964c2f40957'
TRACE_FIELDS=('clock','channel','analysis_phase','synthesis_phase','base_hz','target_hz','phase_correction_hz',
 'tracker_hz','local_period','hold_frames','effective_voiced','observed_active','seeded','grain_ready',
 'blend','analysis_marks','synthesis_marks','accepted_observations','rejected_phase_pairs','source_bounded',
 'formant_ratio','smoothed_pitch','smoothed_formant')
METRICS=('ticks','seeded_ticks','observed_ticks','effective_voiced_ticks','ready_ticks','active_ticks',
 'blend_sum','overlap_min','overlap_max','unsupported_calls','cursor_bad','analysis_hz_min','analysis_hz_max',
 'synthesis_hz_min','synthesis_hz_max','unity_phase_max_error','clock_ratio_max_error')


def load_base():
    if sha256(BASE)!=BASE_SHA:raise ValueError('Reviewed085 source changed')
    spec=importlib.util.spec_from_file_location('voxshift_f500_observer085',BASE)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def instrument(header):
    """Extend085's read-only counters; injected085 fixture/schedules stay disabled."""
    base=load_base()
    result=base.instrumentation(header)
    globals_='''
#include <vector>
inline std::array<std::array<double,17>,2> ar{};
inline std::array<std::array<double,2>,2> arPrevious{};
inline std::array<bool,2> arSeeded{};
inline std::array<bool,2> arReady{},arBounded{};
inline std::array<std::int64_t,2> arClock{{-1,-1}};
inline int arStride=0;
inline std::vector<std::array<double,23>> arTrace;
inline std::array<std::array<double,3>,2> arContribution{};
'''
    # Existing includes are before namespace vox; vector must also be included
    # before the namespace, never accidentally define vox::std.
    result='#include <vector>\n'+result
    result=base.replace_once(result,'class Engine {',globals_.replace('#include <vector>\n','')+'\nclass Engine {')
    result=base.replace_once(result,'        au.fill(0); auPreviousClock=-1;',
        '        au.fill(0); auPreviousClock=-1; ar={};arPrevious={};arSeeded={};arReady={};arBounded={};arClock={{-1,-1}};arTrace.clear();arContribution={};')
    observation=r'''
    void auditDiagnosticTick(){
        const double pitch=std::pow(2.,bound(pitch_,-12,12)/12.);
        for(int ch=0;ch<2;++ch){auto& m=ar[ch];const auto count=m[0]++;
            m[1]+=phaseSeeded_[ch];m[2]+=waveActive_[ch];m[3]+=f400Voiced_[ch];
            m[4]+=arReady[ch];m[5]+=grainMix_[ch]>1.e-7f;m[6]+=grainMix_[ch];
            if(arClock[ch]>=0&&clock_!=arClock[ch]+1)++m[10];
            if(arSeeded[ch]&&phaseSeeded_[ch]&&clock_==arClock[ch]+1){
                const double da=cycleWrap(analysisPhase_[ch]-arPrevious[ch][0]);
                const double ds=cycleWrap(synthesisPhase_[ch]-arPrevious[ch][1]);
                const double a=da*sr_,s=ds*sr_;
                if(m[11]==0||a<m[11])m[11]=a;m[12]=std::max(m[12],a);
                if(m[13]==0||s<m[13])m[13]=s;m[14]=std::max(m[14],s);
                m[16]=std::max(m[16],std::fabs(ds-pitch*da));
            }
            if(unityClocks_[ch])m[15]=std::max(m[15],std::fabs(halfWrap(analysisPhase_[ch]-synthesisPhase_[ch])));
            arClock[ch]=clock_;arSeeded[ch]=phaseSeeded_[ch];arPrevious[ch]={analysisPhase_[ch],synthesisPhase_[ch]};
            if(arStride>0&&clock_%arStride==0)arTrace.push_back({double(clock_),double(ch),analysisPhase_[ch],synthesisPhase_[ch],
                baseFrequency_[ch],targetFrequency_[ch],phaseCorrection_[ch],double(grainTrackers_[ch].hz),f400Period_[ch],
                double(f400Hold_[ch]),double(f400Voiced_[ch]),double(waveActive_[ch]),double(phaseSeeded_[ch]),double(arReady[ch]),
                double(grainMix_[ch]),double(analysisCount_[ch]),double(markCount_[ch]),double(acceptedObservations_[ch]),
                double(rejectedPhasePairs_[ch]),double(arBounded[ch]),std::pow(2.,bound(formant_,-12,12)/12.),double(pitch_),double(formant_)});
        }
    }
'''
    result=base.replace_once(result,'    static double cycleWrap(double p)',observation+'\n    static double cycleWrap(double p)')
    result=base.replace_once(result,'        auditTick(c);','        auditTick(c);auditDiagnosticTick();')
    result=base.replace_once(result,'            grainMix_[ch]+=coef_*((grainActive?1.f:0.f)-grainMix_[ch]);',
        '            arReady[ch]=grainAvailableNow[ch];arBounded[ch]=sourceBounded;\n            grainMix_[ch]+=coef_*((grainActive?1.f:0.f)-grainMix_[ch]);')
    result=base.replace_once(result,'        if(!supported)++au[AU_UNSUPPORTED_GRAIN_CALLS];',r'''
        if(!supported)++au[AU_UNSUPPORTED_GRAIN_CALLS];
        double overlap=0;
        for(int j=0;j<markCount_[ch];++j){const auto& m=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+j)%Marks];
            const double u=std::fabs(ratio*(double(clock_)-N-m.at)/m.period);if(u<1)overlap+=(1-u)/m.pitch;}
        auto& met=ar[ch];
        if(met[5]==0||overlap<met[7])met[7]=overlap;
        met[8]=std::max(met[8],overlap);met[9]+=!supported;
''')
    # Remove085's mutating test controls/fixture entirely in this version.
    start='void tick(float left,float right,float& outL,float& outR,const Controls& originalControls){\n        Controls c=originalControls;\n        if(auMode==3)c.formant=clock_<static_cast<std::int64_t>(sr_)?(originalControls.formant==0?12:-originalControls.formant):originalControls.formant;\n        if(auMode==1)c.pitch=clock_<static_cast<std::int64_t>(1.5*sr_)?-12:(clock_<static_cast<std::int64_t>(3*sr_)?12:(clock_<static_cast<std::int64_t>(4.5*sr_)?-12:12));'
    result=base.replace_once(result,start,'void tick(float left,float right,float& outL,float& outR,const Controls& c){')
    result=base.replace_once(result,'        auditFixture();\n','')
    result=base.replace_once(result,'        return sum*std::pow(ratio,0.5f);',
        '        {const float observed=sum*std::pow(ratio,0.5f);auto& m=arContribution[ch];++m[0];m[1]+=double(observed)*observed;m[2]+=observed==0;}\n        return sum*std::pow(ratio,0.5f);')
    return result


EXPORTS='''
extern "C" __attribute__((visibility("default"))) double f500_audit_value(int i){return i>=0&&i<vox::AU_COUNT?vox::au[i]:-1;}
extern "C" __attribute__((visibility("default"))) double f500_diag_metric(int ch,int i){return ch>=0&&ch<2&&i>=0&&i<17?vox::ar[ch][i]:-1;}
extern "C" __attribute__((visibility("default"))) double f500_diag_contribution(int ch,int i){return ch>=0&&ch<2&&i>=0&&i<3?vox::arContribution[ch][i]:-1;}
extern "C" __attribute__((visibility("default"))) void f500_diag_stride(int n){vox::arStride=n>0?n:0;}
extern "C" __attribute__((visibility("default"))) int f500_diag_rows(){return int(vox::arTrace.size());}
extern "C" __attribute__((visibility("default"))) double f500_diag_value(int row,int col){return row>=0&&row<int(vox::arTrace.size())&&col>=0&&col<23?vox::arTrace[row][col]:-1;}
'''


def prepare(args):
    sealed,runtime,records=native75.preflight(args)
    args.output.mkdir(parents=True,exist_ok=False)
    rows=[]
    for candidate in sealed['candidates']:
        build=json.loads(checked(candidate['build_provenance']).read_text())
        parent=Path(build['build_argv'][0]);target=args.output/'projects'/candidate['candidate_id']
        shutil.copytree(parent/'src',target/'src');shutil.copy2(parent/'plugin.json',target/'plugin.json')
        header=target/'src/VoiceEngine.h';header.write_text(instrument(header.read_text()))
        cpp=target/'src/VoxShift.cpp';cpp.write_text(cpp.read_text()+EXPORTS)
        rows.append({'id':candidate['candidate_id'],'parent':candidate,'project':str(target),
            'parent_sources':bundle_hashes(parent/'src'),'instrumented_sources':bundle_hashes(target/'src'),
            'definitions':candidate['definitions']})
    plan={'schema':'voxshift-f500-observational-finalists-v1','status':'prepared_no_build_or_native_capture',
        'rows':rows,'script_sha256':sha256(__file__),'base_reproducer':{'path':str(BASE),'sha256':sha256(BASE)},
        'frozen_files':records,'metrics':METRICS,'trace_fields':TRACE_FIELDS,
        'mutation_policy':'085 fixture and schedule calls removed; only observational mode0 counters/exporters',
        'release_audio_equivalence':'all75 retained ordinary outputs must match sample bytes before accepting any diagnostic telemetry',
        'all_requested_functional_properties_pass':False}
    plan['compiler_attestation']=sealed['compiler_attestation']
    from hashlib import sha256 as digest
    plan['diagnostics']=[{k:v for k,v in case.items() if k!='source'}|{
        'input_frames':len(case['source']),
        'input_raw_float32_sha256':digest(case['source'].astype('<f4').tobytes()).hexdigest()}
        for case in diagnostics()]
    plan['energy_policy']={'operation':'shared band_energy_db on complete 48000..144000 steady region',
        'nperseg':96000,'noverlap':0,'power_floor':1e-30,
        'bands':'all half-open bands0..Nyquist split at each expected harmonic +/-1Hz; sum every STFT time frame',
        'interpretation':'descriptive expected-line bands and complementary bands; leakage/padding remain, no fitted audio or acceptance threshold'}
    write_json(args.output/'telemetry-plan.json',plan)
    return plan


def build(plan_path):
    plan=json.loads(Path(plan_path).read_text())
    if plan['script_sha256']!=sha256(__file__):raise ValueError('Telemetry adapter changed')
    checked(plan['base_reproducer'])
    compiler=json.loads(checked(plan['compiler_attestation']).read_text())
    for rec in plan['frozen_files']:checked(rec)
    spec=importlib.util.spec_from_file_location('f500_093_sdk',ROOT/'scripts/build.py')
    sdk=importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
    builds=[]
    for row in plan['rows']:
        project=Path(row['project'])
        if bundle_hashes(project/'src')!=row['instrumented_sources']:raise ValueError('Observational source changed')
        binary=project/'build/native/voxshift.dylib'
        if binary.exists():raise FileExistsError('Observational binary build already attempted')
        argv=[str(project),'--target','native','--toolchain','gcc','--native-toolchain','system',
              *[part for definition in row['definitions'] for part in ('--define',definition)]]
        logfile=project.parent.parent/(row['id']+'-build.log')
        with logfile.open('x') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
            builder=sdk.Builder(sdk.parse_args(argv),str(project),sdk.load_manifest(str(project)))
            if builder.system_cxx!=compiler['compiler_command']:raise ValueError('Observational compiler command differs from public seal')
            if not builder.build_native(str(binary)):raise RuntimeError('Observational SDK build failed')
        builds.append({**row,'binary':str(binary),'binary_sha256':sha256(binary),'build_argv':argv,
                       'compiler':builder.system_cxx,'build_log':{'path':str(logfile),'sha256':sha256(logfile)}})
        write_json(Path(plan_path).with_name('telemetry-builds.json'),{'plan_sha256':sha256(plan_path),'rows':builds})
    return builds


def query(library):
    base=load_base()
    value=library.f500_audit_value;value.argtypes=[C.c_int];value.restype=C.c_double
    metric=library.f500_diag_metric;metric.argtypes=[C.c_int,C.c_int];metric.restype=C.c_double
    contribution=library.f500_diag_contribution;contribution.argtypes=[C.c_int,C.c_int];contribution.restype=C.c_double
    rows=library.f500_diag_rows;rows.restype=C.c_int
    sample=library.f500_diag_value;sample.argtypes=[C.c_int,C.c_int];sample.restype=C.c_double
    audit={name:value(i) for i,name in enumerate(base.NAMES)}
    return {'audit085':audit,'channels':[{name:metric(ch,i) for i,name in enumerate(METRICS)} for ch in range(2)],
            'actual_grain_value_observations':[{'calls':contribution(ch,0),'sum_squares':contribution(ch,1),
                'zero_value_calls':contribution(ch,2),'meaning':'actual grain return value before downstream wet coloration/blend'} for ch in range(2)],
            'trace_fields':TRACE_FIELDS,'trace':[[sample(row,col) for col in range(len(TRACE_FIELDS))] for row in range(rows())],
            'zero_extension_read_fraction':None if audit['read_calls']==0 else 1-audit['read_accepted']/audit['read_calls'],
            'excluded_nonobservational_checks':['085 phase_bad_accepted and read_bad_accepted are unused counters, not accepted-read safety evidence'],
            'all_requested_functional_properties_pass':False}


def worker(config_path,manifest_path):
    """Own ABI/event semantics only; shared transport stays in DSP Lab."""
    cfg=json.loads(Path(config_path).read_text())
    checked({'path':cfg['plugin'],'sha256':cfg['binary_sha256']})
    raw=sys.stdin.buffer.read()
    if not raw or len(raw)%8:raise ValueError('Incomplete stereo float32 source')
    source=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    if not np.isfinite(source).all():raise ValueError('Nonfinite diagnostic source')
    library=C.CDLL(cfg['plugin'])
    stride=library.f500_diag_stride;stride.argtypes=[C.c_int];stride(cfg.get('trace_stride',0))
    sys.path.insert(0,str(ROOT/'comparison'))
    if not cfg.get('events') and not cfg.get('dirty_reset'):
        from candidate_host import render
        output,manifest=render(cfg['plugin'],source,cfg['rate'],cfg['block'],cfg['controls'])
    else:
        spec=importlib.util.spec_from_file_location('f500_093_abi',ROOT/'mpc-skin/tests/test_concept_ui.py')
        abi=importlib.util.module_from_spec(spec);spec.loader.exec_module(abi)
        events=cfg.get('events',[])
        frames=[e['frame'] for e in events]
        if frames!=sorted(set(frames)) or any(not 0<=n<len(source) for n in frames):raise ValueError('Invalid exact event positions')
        readbacks=[]
        with abi.loaded(Path(cfg['plugin']),cfg['rate'],cfg['block']) as (effect,dispatch,_,__):
            effect_state=effect.contents
            if (effect_state.magic!=0x56737450 or effect_state.uniqueID!=0x467A6852
                    or (effect_state.numInputs,effect_state.numOutputs,effect_state.numParams)!=(2,2,11)):
                raise ValueError('Unexpected diagnostic VoxShift ABI')
            def controls(values,frame):
                if set(values)!=set(native75.DEFAULTS):raise ValueError('Every diagnostic control must be explicit')
                row={'frame':frame,'controls':{}}
                for index,(name,(low,high)) in enumerate(zip(native75.DEFAULTS,abi.RANGES)):
                    value=values[name]
                    if not math.isfinite(value) or not low<=value<=high:raise ValueError('Invalid diagnostic control')
                    normalized=(value-low)/(high-low)
                    effect.contents.setParameter(effect,index,normalized)
                    actual=float(effect.contents.getParameter(effect,index))
                    if not math.isfinite(actual) or abs(actual-normalized)>1e-6:raise ValueError('Diagnostic control readback failed')
                    row['controls'][name]={'requested':value,'normalized':actual,'units':low+actual*(high-low)}
                readbacks.append(row)
            controls(cfg['controls'],0);dispatch(12,value=0);dispatch(12,value=1)
            def render_events():
                result=np.empty_like(source);current=dict(cfg['controls']);start=0
                for event in [*events,{'frame':len(source),'controls':{}}]:
                    stop=event['frame']
                    if stop>start:result[start:stop]=abi.process(effect,source[start:stop],cfg['block'])
                    if stop<len(source):current.update(event['controls']);controls(current,stop)
                    start=stop
                return result
            dirty_stats=None
            if cfg.get('dirty_reset'):
                dirty=render_events()
                dirty_stats={'finite':bool(np.isfinite(dirty).all()),'frames':len(dirty)}
                controls(cfg['controls'],0)
                dispatch(12,value=0);dispatch(12,value=1)
            output=render_events()
            manifest={'settings':cfg['controls'],'events':events,'readbacks':readbacks,
                'frames':len(source),'sample_rate':cfg['rate'],'block_size':cfg['block'],
                'reported_latency_samples':effect.contents.initialDelay,
                'lifecycle':'existing own ABI helper double-open/program0; explicit controls then mains off/on; exact event positions',
                'dirty_reset':dirty_stats,'host_latency_compensation':False,'normalization':'none'}
    if output.shape!=source.shape or not np.isfinite(output).all():raise ValueError('Invalid diagnostic output')
    manifest['telemetry093']=query(library);manifest['plugin_sha256']=sha256(cfg['plugin'])
    write_json(manifest_path,manifest);sys.stdout.buffer.write(output.astype('<f4').tobytes())


def fixture(f0,rate=48000,seconds=3.):
    """Explicit085 cosine-envelope formula, fixed gain/fades; synthetic only."""
    if rate==48000 and seconds==3. and f0 in native75.FREQUENCIES:return native75.profile(f0)
    t=time_axis(rate,round(seconds*rate));harmonics=np.arange(1,math.floor(.45*rate/f0)+1)
    amplitudes=native75.envelope(harmonics*f0)
    gain=10**(-18/20)/np.sqrt(.5*np.sum(amplitudes**2))
    body=sum(tone(t+1/(4*k*f0),k*f0,amplitude=a) for k,a in zip(harmonics,amplitudes))*gain
    body*=linear_fade(t,seconds,.01)
    return np.pad(stereo(body).astype(np.float32),((rate//4,rate),(0,0)))


def diagnostics():
    """Materialize fixed085 named families before any finalist capture.

    Gaps/noise whose exact waveform was not specified in085 receive explicit
    immutable plugin-owned recipes here; no result-dependent choices or fits.
    Static48k block128 corners reuse retained75 outputs instead of recapture.
    """
    cases=[]
    def add(identifier,source,controls=None,events=None,rate=48000,block=128,**extra):
        cases.append({'id':identifier,'source':source,'rate':rate,'block':block,
                      'controls':{**native75.DEFAULTS,**(controls or {})},'events':events or [],**extra})
    source=fixture(250)
    for name,key in [('pitch-isolation','Pitch'),('formant-isolation','Formant')]:
        add(name,source,events=[{'frame':12000+round(i*.75*48000),'controls':{key:v}} for i,v in enumerate((0,12,-12,0))])
    corners=[{'frame':12000+round(i*.75*48000),'controls':{'Pitch':p,'Formant':f}} for i,(p,f) in enumerate(((0,0),(12,-12),(-12,12),(0,0)))]
    add('simultaneous-corners',source,events=corners)
    add('simultaneous-corners-dirty-reset',source,events=corners,dirty_reset=True)
    slow=fixture(65,seconds=1.)[12000:60000];fast=fixture(1000,seconds=1.)[12000:60000]
    add('slow-fast-ring',np.pad(np.concatenate((slow,fast)),((12000,48000),(0,0))),
        {'Pitch':-12,'Formant':-12},events=[{'frame':60000,'controls':{'Pitch':12}}])
    voiced=fixture(250,seconds=1.)[12000:60000]
    noise=normal_noise(10**(-18/20),(24000,2),seed=500093).astype(np.float32)
    fallback=np.concatenate((np.zeros((24000,2),np.float32),voiced,noise,voiced,np.zeros((24000,2),np.float32)))
    for p,f in ((0,12),(12,0),(-12,12)):add(f'fallback-p{p}-f{f}',np.pad(fallback,((12000,48000),(0,0))),{'Pitch':p,'Formant':f})
    for gap in (0,.017,.043,.101,.257):
        suffix=fixture(250)[12000:156000]
        for history in (125,500):
            prior=fixture(history,seconds=.5)[12000:36000]
            body=np.concatenate((prior,np.zeros((round(gap*48000),2),np.float32),suffix))
            add(f'history-{history}-gap{round(gap*48000)}',np.pad(body,((12000,48000),(0,0))),{'Formant':6},
                suffix_start_frame=12000+24000+round(gap*48000))
    l,r=fixture(125)[:,0],fixture(500)[:,0]
    noise_full=np.zeros(len(l),np.float32);noise_full[12000:156000]=normal_noise(10**(-18/20),144000,seed=500094).astype(np.float32)
    layouts={'different':np.column_stack((l,r)),'swapped':np.column_stack((r,l)),
        'left-only':np.column_stack((l,np.zeros_like(l))),'right-only':np.column_stack((np.zeros_like(l),l)),
        'noise-left':np.column_stack((noise_full,r)),'noise-right':np.column_stack((r,noise_full))}
    for p,f in ((0,6),(12,0),(-12,12)):
        for name,audio in layouts.items():add(f'channels-{name}-p{p}-f{f}',audio,{'Pitch':p,'Formant':f})
    for p,f in ((12,-12),(-12,12)):
        for block in (1,32,127,128,511):
            add(f'block{block}-p{p}-f{f}',source,{'Pitch':p,'Formant':f},block=block,
                reuse_static=block==128)
    for p,f in ((0,0),(12,-12),(-12,12)):add(f'unsupported96-p{p}-f{f}',fixture(250,96000),{'Pitch':p,'Formant':f},rate=96000)
    return cases


def energy_report(audio,expected,rate=48000):
    """Declared target-line/complement band energy via the shared STFT API."""
    if len(audio)<144000 or rate!=48000:return {'status':'not_measured_outside_declared_static_region'}
    selected=audio[48000:144000]
    lines=np.arange(1,int((rate/2-1)//expected)+1)*expected
    edges=np.unique(np.r_[0.,np.column_stack((lines-1,lines+1)).reshape(-1),rate/2])
    bands=band_energy_db(selected,rate,edges,nperseg=96000,noverlap=0,power_floor=1e-30)
    powers=10**(bands/10)
    centers=(edges[:-1]+edges[1:])/2
    on_line=np.asarray([np.min(np.abs(lines-center))<=1 for center in centers])
    return {'expected_harmonic_hz':expected,'half_width_hz':1.,'expected_line_energy':powers[on_line].sum(axis=(0,2)).tolist(),
            'complementary_energy':powers[~on_line].sum(axis=(0,2)).tolist(),
            'nperseg':96000,'noverlap':0,'power_floor':1e-30,'stft_time_frames':bands.shape[-1],
            'raw_band_edges_hz':edges.tolist(),'raw_band_energy_db':bands.tolist(),
            'meaning':'descriptive STFT energy with leakage and boundary padding; no off-grid audibility or quality threshold'}


def diagnostic_audio(audio,case):
    """Retain raw per-channel F0/phase/level observations with no target fitting."""
    rate=case['rate'];start=min(round(.75*rate),len(audio)//4)
    stop=len(audio)-rate
    if stop-start<2*(math.floor(rate/30)+1):start=0;stop=len(audio)
    channels=[]
    for ch in range(2):
        result={'yin':yin_f0(audio,rate,fmin=30,fmax=2200,threshold=.15,rms_floor=1e-6,
            start_frame=start,stop_frame=stop,channel=ch)}
        suffix=case.get('suffix_start_frame')
        if suffix is not None:
            low=suffix+36000;high=suffix+132000
            components=harmonic_components(audio,250,rate,start_frame=low,stop_frame=high,max_harmonics=3,channel=ch)
            result['suffix_h1_h2_h3']=[{'real':float(z.real),'imag':float(z.imag),
                'amplitude':float(abs(z)),'phase_radians':float(np.angle(z))} for z in components]
            result['phase_region']=[low,high]
        channels.append(result)
    segments=[]
    if case['id'] in ('pitch-isolation','formant-isolation','simultaneous-corners','simultaneous-corners-dirty-reset'):
        current=dict(case['controls'])
        for index,event in enumerate(case['events']):
            current.update(event['controls']);low=event['frame']+12000
            high=min(event['frame']+33600,len(audio)-rate)
            selected=yin_f0(audio,rate,fmin=30,fmax=2200,threshold=.15,rms_floor=1e-6,
                start_frame=low,stop_frame=high,channel=0)
            actual=selected['frequency_hz'];expected=250*2**(current['Pitch']/12)
            error=None if actual is None else float(1200*np.log2(actual/expected))
            shape=None
            if actual is not None:
                levels=harmonic_levels(audio,actual,rate,start_frame=low,stop_frame=high,max_harmonics=int(8000//actual),channel=0)
                shape=native75.shape_measure(np.arange(1,len(levels)+1)*actual,levels)
            segments.append({'event':event,'controls':dict(current),'analysis_frames':[low,high],
                'yin':selected,'expected_f0_hz':expected,'selected_f0_error_cents':error,
                'selected_f0_within_existing20_cent_limit':error is not None and abs(error)<=20,
                'envelope':shape,'envelope_desired_st':current['Formant'],
                'envelope_within_existing1_st_limit':shape is not None and shape['confidence_pass'] and abs(shape['shift_st']-current['Formant'])<=1})
    return {'channels':channels,'segments':segments,'peak':float(np.max(np.abs(audio))),'rms':rms(audio,dtype=np.float64),
            'dc':np.mean(audio.astype(float),axis=0).tolist(),'frames':len(audio),
            'phase_history_verdict':'raw contrasts retained; no undeclared numerical phase tolerance or phase fit',
            'audio_f0_region':[start,stop],'audio_f0_scope':'stationary-region descriptor only on changing-input diagnostics; no target correction'}


def observation_checks(telemetry,frames,controls,rate):
    """Scoped exact counter checks; unused counters cannot establish safety."""
    audit=telemetry['audit085'];base=load_base()
    bad=[key for key in base.BAD if key not in ('phase_bad_accepted','read_bad_accepted')]
    checks={key:audit[key]==0 for key in bad}
    checks.update(actual_tick_count=audit['ticks']==frames,
        per_channel_cursor_increment_one=all(ch['cursor_bad']==0 and ch['ticks']==frames for ch in telemetry['channels']),
        common_p1_phase_exact=all(ch['unity_phase_max_error']==0 for ch in telemetry['channels']),
        analysis_ring_below_capacity=audit['analysis_max']<512,
        synthesis_ring_below_capacity=audit['synthesis_max']<1024)
    expected_grains=rate==48000 and (controls['Pitch']!=0 or controls['Formant']!=0)
    contribution=telemetry['actual_grain_value_observations']
    return {'exact_observational_checks':checks,
        'exact_observational_checks_pass':all(checks.values()),
        'static_voiced_tdpsola_requested':expected_grains,
        'actual_nonzero_grain_contribution':all(c['calls']>0 and c['sum_squares']>0 for c in contribution),
        'voiced_static_contribution_gate':None if not expected_grains else all(c['calls']>0 and c['sum_squares']>0 for c in contribution),
        'full_source_cursor_or_read_safety_claim':False,
        'limitations':['guard classification and original source expressions retained; unused counters excluded',
            'clock velocity ranges and numerical relation error are raw observations, without an invented tolerance',
            'unsupported/high-rate and one-sided/silent diagnostics do not require both channels to contribute grains']}


def comparisons(output,build,proc):
    """Measure reset/chunk equality and unfitted history contrasts from retained audio."""
    result={'reset':{},'blocks':[],'history':[],'phase_tolerance':'unadjudicated; no numerical phase tolerance invented'}
    def read(name):return read_float32_stereo(Path(output)/(build['id']+'-'+name)/'output.wav',48000)
    a,b=read('simultaneous-corners'),read('simultaneous-corners-dirty-reset')
    result['reset']={'byte_equal':bool(np.array_equal(a,b)),
        'max_abs_error':float(np.max(np.abs(a.astype(float)-b.astype(float))))}
    for pitch,formant in ((12,-12),(-12,12)):
        baseline=read(f'static-f0250-p{pitch}-f{formant}')
        for block in (1,32,127,511):
            actual=read(f'block{block}-p{pitch}-f{formant}')
            result['blocks'].append({'pitch':pitch,'formant':formant,'block':block,'reference_block':128,
                'byte_equal':bool(np.array_equal(actual,baseline)),
                'max_abs_error':float(np.max(np.abs(actual.astype(float)-baseline.astype(float))))})
    rows={r['id']:r for r in proc['diagnostics']}
    for gap in (0,816,2064,4848,12336):
        for ch in range(2):
            left=rows[f'history-125-gap{gap}']['audio']['channels'][ch]['suffix_h1_h2_h3']
            right=rows[f'history-500-gap{gap}']['audio']['channels'][ch]['suffix_h1_h2_h3']
            amplitudes=[x['amplitude'] for x in [*left,*right]];strongest=max(amplitudes)
            reliable=all(a>=1e-4 and a>=strongest*.001 for a in amplitudes)
            phase=[float(np.angle(complex(a['real'],a['imag'])/complex(b['real'],b['imag'])))
                if b['amplitude']>0 else None for a,b in zip(left,right)]
            pattern=None if any(p is None for p in phase) else float(np.angle(np.exp(1j*(phase[2]-2*phase[1]+phase[0]))))
            result['history'].append({'gap_frames':gap,'channel':ch,'wrapped_h1_h2_h3_contrasts_radians':phase,
                'wrapped_h3_minus2h2_plush1_radians':pattern,'phase_reliable_existing_minus80dBFS_and60dB_rule':reliable,
                'pass':None,'raw_amplitudes':amplitudes})
    return result


def execute(builds_path,ordinary_root,output):
    """Compare instrumented75 to retained ordinary WAVs, then run named diagnostics.

    This is the only actual-native telemetry execution path. No ordinary output
    is recaptured. A changed/absent baseline aborts before its instrumented call.
    All observed audio/configs/manifests are retained locally, including errors.
    No phase/ambiguity/telemetry gap can turn the global functional verdict true.
    """
    output=Path(output)
    if output.exists():raise FileExistsError('Telemetry output must be new; no retry')
    builds_path=Path(builds_path);builds=json.loads(builds_path.read_text())
    plan_path=builds_path.with_name('telemetry-plan.json')
    if sha256(plan_path)!=builds['plan_sha256']:raise ValueError('Telemetry plan changed')
    plan=json.loads(plan_path.read_text())
    if plan['script_sha256']!=sha256(__file__):raise ValueError('Telemetry source changed')
    checked(plan['base_reproducer'])
    for record in plan['frozen_files']:checked(record)
    ordinary_root=Path(ordinary_root)
    ordinary_path=ordinary_root/'report.json';ordinary=json.loads(ordinary_path.read_text())
    if ordinary['status']!='complete_selected_estimate_audio_properties_only' or not ordinary['checked_artifacts_unchanged']:
        raise ValueError('Complete retained ordinary75 report required')
    if set(ordinary['processors'])!={r['id'] for r in builds['rows']}:raise ValueError('Ordinary/instrumented finalist roster differs')
    ordinary_records=json.loads((ordinary_root/'checked-artifacts.json').read_text())
    if sha256(ordinary_root/'checked-artifacts.json')!=ordinary['checked_artifacts_sha256']:raise ValueError('Ordinary retained inventory changed')
    for record in ordinary_records:checked(record)
    report={'status':'running','builds':{'path':str(builds_path),'sha256':sha256(builds_path)},
            'ordinary_report':{'path':str(ordinary_path),'sha256':sha256(ordinary_path)},
            'processors':{},'native_capture_attempts':0,'ordinary_recaptures':0,
            'all_requested_functional_properties_pass':False}
    output.mkdir(parents=True)
    write_json(output/'report.json',report)
    retained=[]
    instrumented_records=[]
    with audio_workspace() as temporary:
        scratch=Path(temporary)
        try:
            def capture(build,case):
                identifier=build['id']+'-'+case['id'];directory=scratch/identifier;directory.mkdir()
                source=case['source'];rate=case['rate']
                config={k:v for k,v in case.items() if k not in ('source','id','reuse_static','suffix_start_frame')}
                config.update(plugin=build['binary'],binary_sha256=build['binary_sha256'],trace_stride=0 if case['id'].startswith('static-') else 128)
                write_json(directory/'config.json',config)
                wavfile.write(directory/'input.wav',rate,source)
                report['native_capture_attempts']+=1;report['current_case']=identifier;write_json(output/'report.json',report)
                audio=render_float32([sys.executable,'-B',Path(__file__),'worker',directory/'config.json',directory/'manifest.json'],source)
                wavfile.write(directory/'output.wav',rate,audio)
                reread=read_float32_stereo(directory/'output.wav',rate)
                if not np.array_equal(reread,audio):raise ValueError('Independent telemetry output reread differs')
                manifest=json.loads((directory/'manifest.json').read_text())
                if manifest['plugin_sha256']!=build['binary_sha256']:raise ValueError('Instrumented binary capture identity differs')
                destination=output/identifier
                shutil.move(str(directory),str(destination))
                retained.extend({'path':str(p),'sha256':sha256(p)} for p in destination.iterdir() if p.is_file())
                return reread,manifest,destination
            for build in builds['rows']:
                checked({'path':build['binary'],'sha256':build['binary_sha256']})
                instrumented_records.append({'path':build['binary'],'sha256':build['binary_sha256']})
                if 'build_log' in build:
                    checked(build['build_log']);instrumented_records.append(build['build_log'])
                if bundle_hashes(Path(build['project'])/'src')!=build['instrumented_sources']:raise ValueError('Instrumented source differs')
                parent=build['parent'];ordinary_rows=ordinary['processors'][build['id']]['rows']
                if ordinary['processors'][build['id']]['identity']!=parent:raise ValueError('Ordinary source/build binding differs')
                native75.aggregate(ordinary_rows)
                proc={'static':[],'diagnostics':[]};report['processors'][build['id']]=proc
                sources={f:native75.profile(f) for f in native75.FREQUENCIES}
                for row in ordinary_rows:
                    source=sources[row['f0']];oldcase=ordinary_root/row['id']
                    if sha256(oldcase/'output.wav')!=row['output_sha256']:raise ValueError('Ordinary output hash differs')
                    baseline_audio=read_float32_stereo(oldcase/'output.wav',48000)
                    case={'id':f'static-f0{row["f0"]}-p{row["pitch"]}-f{row["formant"]}',
                        'source':source,'rate':48000,'block':128,'events':[],
                        'controls':{**native75.DEFAULTS,'Pitch':row['pitch'],'Formant':row['formant']}}
                    audio,manifest,directory=capture(build,case)
                    equal=np.array_equal(audio,baseline_audio)
                    result={'id':case['id'],'ordinary_case':row['id'],'sample_bytes_equal':bool(equal),
                        'max_abs_error':float(np.max(np.abs(audio.astype(float)-baseline_audio.astype(float)))),
                        'ordinary_output_sha256':row['output_sha256'],'instrumented_output_sha256':sha256(directory/'output.wav'),
                        'telemetry':manifest['telemetry093'],'energy':energy_report(audio,row['f0']*2**(row['pitch']/12))}
                    result['observational_checks']=observation_checks(manifest['telemetry093'],len(audio),case['controls'],case['rate'])
                    write_json(directory/'equivalence.json',result);retained.append({'path':str(directory/'equivalence.json'),'sha256':sha256(directory/'equivalence.json')})
                    proc['static'].append(result);write_json(output/'report.json',report)
                    if not equal:raise ValueError('Observational build changes ordinary audio: '+row['id'])
                proc['all75_observational_audio_equal']=True
                for case in diagnostics():
                    if case.get('reuse_static'):
                        proc['diagnostics'].append({'id':case['id'],'reused_static_case':f'static-f0250-p{case["controls"]["Pitch"]}-f{case["controls"]["Formant"]}',
                            'new_capture':False});continue
                    audio,manifest,directory=capture(build,case)
                    result={'id':case['id'],'telemetry':manifest['telemetry093'],'audio':diagnostic_audio(audio,case),'new_capture':True}
                    write_json(directory/'observations.json',result);retained.append({'path':str(directory/'observations.json'),'sha256':sha256(directory/'observations.json')})
                    proc['diagnostics'].append(result);write_json(output/'report.json',report)
                proc['comparisons']=comparisons(output,build,proc)
                if bundle_hashes(Path(build['project'])/'src')!=build['instrumented_sources']:raise ValueError('Instrumented source changed after captures')
            for rec in [*plan['frozen_files'],*ordinary_records,*instrumented_records,*retained,report['builds'],report['ordinary_report']]:checked(rec)
            report['status']='complete_observations_with_explicit_unadjudicated_properties'
            report['current_case']=None;report['frozen_artifacts_unchanged']=True
            write_json(output/'checked-artifacts.json',retained);write_json(output/'report.json',report)
            return report
        except BaseException as error:
            report.update(status='failed_no_retry',error=str(error),traceback=traceback.format_exc())
            shutil.move(str(scratch),str(output/'failed-audio-workspace'))
            write_json(output/'report.json',report);write_json(output/'failure.json',report);raise


def main():
    if len(sys.argv)>1 and sys.argv[1]=='worker':
        try:worker(sys.argv[2],sys.argv[3])
        except BaseException as error:
            write_json(Path(sys.argv[3]).with_name('worker-failure.json'),
                {'status':'failed_no_retry','error':str(error),'traceback':traceback.format_exc()})
            raise
        return
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    prep=sub.add_parser('prepare')
    for key in ('seal','runtime-record','output'):prep.add_argument('--'+key,type=Path,required=True)
    prep.add_argument('--seal-sha',required=True)
    build_parser=sub.add_parser('build');build_parser.add_argument('--plan',type=Path,required=True)
    execute_parser=sub.add_parser('run');execute_parser.add_argument('--builds',type=Path,required=True)
    execute_parser.add_argument('--ordinary-root',type=Path,required=True);execute_parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.action=='prepare':prepare(args)
    elif args.action=='build':build(args.plan)
    else:execute(args.builds,args.ordinary_root,args.output)

if __name__=='__main__':main()
