"""Focused own-VoxShift native dirty-reset experiment; see predeclared policy."""
from pathlib import Path
import argparse
import ctypes as C
import hashlib
import inspect
import json
import shutil
import sys

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
import candidate_host as host
import formant500_models as models
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

RATE, BLOCK = 48000, 128
MANIFEST = Path('/private/tmp/voxshift-f500-models-v3/candidates.json')
DECLARATION = ROOT / 'evidence/formant-500/agent088-reset-declaration.md'
MODES = ('fresh', 'mains', 'state', 'sample-rate', 'no-reset')


def fixtures():
    """Fixed unnormalized, asymmetric stereo float32 replay/dirty samples."""
    def harmonic(t, frequency, phase):
        return .07*np.sin(2*np.pi*frequency*t+phase) + .025*np.sin(4*np.pi*frequency*t+.3+phase) + .015*np.cos(6*np.pi*frequency*t+.2)
    t = np.arange(3*RATE)/RATE
    replay = np.column_stack((harmonic(t,250,.1), harmonic(t,375,.7)))
    replay[:12000]=0; replay[60000:72336]=0; replay[120000:]=0
    t = np.arange(84000)/RATE
    dirty = np.column_stack((harmonic(t,123,.9),harmonic(t,277,.4)))
    dirty[24000:36336]=0
    dirty[36336:,0]=harmonic(t[36336:],611,.2)
    dirty[36336:,1]=harmonic(t[36336:],83,1.1)
    return replay.astype('float32'),dirty.astype('float32')


def transformed_source():
    original=inspect.getsource(host.render)
    replacements=[
        ('    meter_trace, rendered_frames = [], [0]\n', '    meter_trace, rendered_frames = [], [0]\n    host_rate = [rate]\n'),
        ('        if opcode == 16: return rate\n', '        if opcode == 16: return host_rate[0]\n'),
        ('        dispatch(71)  # startProcess\n', '        dispatch(71)  # startProcess\n        _audit_hook(locals())\n'),
    ]
    source=original
    for before,after in replacements:
        if source.count(before)!=1:raise ValueError('Existing native adapter structure changed')
        source=source.replace(before,after)
    return original,source


def worker(config_path):
    config=json.loads(Path(config_path).read_text())
    replay,dirty=fixtures()
    hook_record={}
    def hook(env):
        e,effect,dispatch=env['e'],env['effect'],env['dispatch']
        controls=env['controls'];mode=config['audit_mode']
        def set_controls(values):
            for index,(name,lower,upper) in enumerate(host.PARAMETERS):
                e.setParameter(effect,index,(values[name]-lower)/(upper-lower))
        def readback():
            result={}
            for index,(name,lower,upper) in enumerate(host.PARAMETERS):
                raw=float(e.getParameter(effect,index))
                actual=lower+raw*(upper-lower)
                if abs(actual-controls[name])>1e-4:raise ValueError('Post-reset control differs: '+name)
                result[name]={'normalized':raw,'units':actual}
            return result
        def process_prefix(source):
            output=np.empty_like(source)
            pointers=C.POINTER(C.c_float)*2
            for start in range(0,len(source),BLOCK):
                frames=min(BLOCK,len(source)-start)
                planar=source[start:start+frames].T.copy()
                result=np.zeros((2,frames),dtype='float32')
                ins=pointers(*(x.ctypes.data_as(C.POINTER(C.c_float)) for x in planar))
                outs=pointers(*(x.ctypes.data_as(C.POINTER(C.c_float)) for x in result))
                e.processReplacing(effect,ins,outs,frames)
                output[start:start+frames]=result.T
            if not np.isfinite(output).all():raise ValueError('Nonfinite dirty prefix')
            return output
        pointer=C.c_void_p()
        size=dispatch(23,ptr=C.cast(C.byref(pointer),C.c_void_p))
        if size<=0:raise ValueError('No native state chunk')
        chunk=C.string_at(pointer,size)
        set_controls({**controls,'Pitch':-controls['Pitch'],'Formant':-controls['Formant']})
        dirty_output=process_prefix(dirty)
        if mode=='mains':
            dispatch(72);dispatch(12,value=0);set_controls(controls);dispatch(12,value=1);dispatch(71)
        elif mode=='state':
            buffer=C.create_string_buffer(chunk)
            if dispatch(24,value=len(chunk),ptr=C.cast(buffer,C.c_void_p))!=1:raise ValueError('Native state load failed')
        elif mode=='sample-rate':
            set_controls(controls)
            env['host_rate'][0]=44100;dispatch(10,opt=44100)
            transition_output=process_prefix(np.zeros((128,2),dtype='float32'))
            env['host_rate'][0]=RATE;dispatch(10,opt=RATE)
            hook_record['transient_44100_output_sha256']=hashlib.sha256(transition_output.tobytes()).hexdigest()
        elif mode=='no-reset':set_controls(controls)
        else:raise ValueError('Unknown dirty reset mode')
        hook_record.update({'mode':mode,'dirty_frames':len(dirty),'dirty_output_sha256':hashlib.sha256(dirty_output.tobytes()).hexdigest(),
                            'target_state_chunk_sha256':hashlib.sha256(chunk).hexdigest(),'target_state_chunk_bytes':len(chunk),
                            'target_readback_after_lifecycle':readback(),'replay_host_rate':env['host_rate'][0]})
    if config['audit_mode']=='fresh':
        modified=host.render
    else:
        _,source=transformed_source();namespace={**vars(host),'_audit_hook':hook}
        exec(compile(source,'<agent088-focused-native-adapter>', 'exec'),namespace)
        modified=namespace['render']
    raw=sys.stdin.buffer.read()
    source=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    if not np.array_equal(source,replay):raise ValueError('Replay fixture mismatch')
    output,manifest=modified(config['plugin'],source,RATE,BLOCK,config['controls'])
    manifest['agent088_dirty_reset']=hook_record or {'mode':'fresh'}
    manifest['reset']='agent088 declared '+config['audit_mode']+' lifecycle; original adapter startup'
    write_json(config['manifest_output'],manifest)
    sys.stdout.buffer.write(output.astype('<f4').tobytes())


def execute(output):
    output.mkdir(parents=True,exist_ok=False)
    declaration_sha=sha256(DECLARATION)
    manifest=json.loads(MANIFEST.read_text())
    replay,dirty=fixtures();original,modified=transformed_source()
    identities={}
    for identifier in ('T005','T084'):
        row=next(x for x in manifest['candidates'] if x['candidate_id']==identifier)
        identity=models.validate_project(row,manifest)
        binary=Path('/private/tmp/voxshift-f500-models-v2')/identifier/'build/native/voxshift.dylib'
        if bundle_hashes(binary.parents[2]/'src')!=bundle_hashes(Path(row['project_dir'])/'src'):raise ValueError('v2/v3 source mismatch')
        identities[identifier]={'model':identity,'binary':str(binary),'binary_sha256':sha256(binary)}
    report={'objective':'Native dirty-state reset/replay functional preflight; no reference fidelity claim',
            'declaration_sha256':declaration_sha,'script_sha256':sha256(__file__),'manifest_sha256':sha256(MANIFEST),
            'adapter_sha256':sha256(host.__file__),'original_render_source_sha256':hashlib.sha256(original.encode()).hexdigest(),
            'focused_render_source_sha256':hashlib.sha256(modified.encode()).hexdigest(),'dsp_lab':toolchain(),
            'rate':RATE,'block':BLOCK,'replay_frames':len(replay),'dirty_frames':len(dirty),
            'input_array_sha256':hashlib.sha256(replay.tobytes()).hexdigest(),'dirty_array_sha256':hashlib.sha256(dirty.tobytes()).hexdigest(),
            'source_review':{'mains_off':'internalSuspend is empty','mains_on':'internalResume always resets',
                            'state_load':'internalLoadState sets pending reset; next process resets',
                            'sample_rate_change':'internalSetSampleRate clears prepared; next process prepares/resets'},
            'identities':identities,'rows':[],'cases_planned':40,'cases_completed':0,'passed':False}
    write_json(output/'report.json',report)
    with audio_workspace() as audio:
        try:
            for identifier in ('T005','T084'):
                binary=identities[identifier]['binary']
                for pitch in (-12,12):
                    for formant in (-12,12):
                        baseline=None
                        for mode in MODES:
                            label=f'{identifier}-p{pitch:+d}-f{formant:+d}-{mode}'
                            capture=output/label;capture.mkdir()
                            config={'plugin':binary,'controls':{**host.DEFAULTS,'Pitch':pitch,'Formant':formant},
                                    'audit_mode':mode,'manifest_output':str(capture/'manifest.json')}
                            write_json(capture/'config.json',config)
                            result=render_float32([sys.executable,__file__,'--worker',str(capture/'config.json')],replay)
                            path=audio/(label+'.wav');wavfile.write(path,RATE,result)
                            independent=read_float32_stereo(path,RATE)
                            if not np.array_equal(independent,result):raise ValueError('Independent output readback differs')
                            if baseline is None:baseline=independent.copy()
                            exact=bool(np.array_equal(independent,baseline))
                            expected_equal=mode!='no-reset'
                            row={'id':label,'candidate':identifier,'controls':config['controls'],'mode':mode,
                                 'frames':len(result),'finite':bool(np.isfinite(result).all()),'sample_bytes_equal_fresh':exact,
                                 'per_channel_equal_fresh':[bool(np.array_equal(independent[:,ch],baseline[:,ch])) for ch in (0,1)],
                                 'per_channel_changed_samples':[int(np.count_nonzero(independent[:,ch]!=baseline[:,ch])) for ch in (0,1)],
                                 'per_channel_max_abs_error':[float(np.max(np.abs(independent[:,ch].astype(float)-baseline[:,ch]))) for ch in (0,1)],
                                 'output_array_sha256':hashlib.sha256(independent.tobytes()).hexdigest(),'output_wav_sha256':sha256(path),
                                 'manifest':json.loads((capture/'manifest.json').read_text()),'manifest_sha256':sha256(capture/'manifest.json'),
                                 'pass':all(bool(np.array_equal(independent[:,ch],baseline[:,ch]))==expected_equal for ch in (0,1))
                                        and len(result)==len(replay) and np.isfinite(result).all()}
                            row['pass']=bool(row['pass'])
                            report['rows'].append(row);report['cases_completed']+=1
                            write_json(output/'report.json',report)
                            if not row['pass']:raise ValueError('Declared reset expectation failed: '+label)
            for identifier,identity in identities.items():
                if sha256(identity['binary'])!=identity['binary_sha256']:raise ValueError('Binary changed')
                row=next(x for x in manifest['candidates'] if x['candidate_id']==identifier)
                if models.validate_project(row,manifest)!=identity['model']:raise ValueError('Model changed')
            if sha256(DECLARATION)!=declaration_sha:raise ValueError('Declaration changed')
            report['passed']=True
            report['audio_retention']={'policy':'disposable after independent DSP Lab finite WAV readback and exact comparisons',
                                       'retained_audio':False,'available_for_later_rehash':False}
            write_json(output/'report.json',report)
        except BaseException as error:
            report['failure']={'type':type(error).__name__,'message':str(error),'retry':False}
            shutil.move(str(audio),str(output/'failed-audio-workspace'))
            write_json(output/'report.json',report)
            raise
    print(json.dumps({'passed':report['passed'],'cases_completed':report['cases_completed'],'report':str(output/'report.json')}))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--worker',type=Path);parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.worker:worker(args.worker)
    else:execute(args.output)
