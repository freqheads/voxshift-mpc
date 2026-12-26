"""Existing frozen35 SDK probe/fixtures; complete-output gate for exact guards."""
from pathlib import Path
import importlib.util
import json
import subprocess
import sys
import time

sys.dont_write_bytecode=True
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,toolchain
import dsp_lab,dsp_lab.hosts,dsp_lab.signals
from dsp_lab.signals import normal_noise
from dsp_lab.workspace import audio_workspace

ROOT=Path('/private/tmp/voxshift-budget36/integration36')
OLD=Path('/private/tmp/voxshift-practical35-recovery')

def write(record):(ROOT/'native-output-comparison.json').write_text(json.dumps(record,indent=2)+'\n')
def identity(path):return {'path':str(path),'sha256':sha256(path)}

def main():
    assert json.loads((ROOT/'sdk-build.json').read_text())['status']=='built_actual_sdk_native_and_a55_metadata_exact'
    assert Path(sys.prefix).resolve()==Path('/private/tmp/voxshift-practical35-tools-env')
    assert Path(dsp_lab.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    plan=json.loads((OLD/'plan35-f391.json').read_text())
    spec=importlib.util.spec_from_file_location('voxshift36_frozen35_existing_fixture',OLD/'practical35.py')
    factory=importlib.util.module_from_spec(spec);spec.loader.exec_module(factory)
    libraries={'baseline34':Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/build/native/voxshift.dylib'),
               'consumer-exact36':ROOT/'build/native/voxshift.dylib'}
    identities={k:identity(v) for k,v in libraries.items()}
    cases=list(plan['cases'])
    for name,pitch,formant,seed in [('guard-noise-primary',-12,12,36023),('guard-noise-secondary',12,-12,36024)]:
        case=dict(plan['cases'][0]);case.update(id=name,pitch=pitch,formant=formant,source_kind='shared-normal-noise',seed=seed,standard_deviation=.05)
        cases.append(case)
    record={'schema':'voxshift-consumer-exact36-native-output-v1','status':'running','started_unix':time.time(),
            'objective':'Exact complete unfitted stereo output and same control/FP readbacks for consumer-only resolver guard/load changes against SDK34.',
            'scope':'Mac SDK standalone unpaced correctness only. No CPU timing, physical latency, device, listening or default promotion claim. Frozen35 probe internally records incidental timings; those rows are discarded and unused.',
            'policy':{'rate':44100,'block':128,'all_frames_including_startup_and_tails':True,'paced':False,'elapsed_idle_waits':False,'fitting':'none','acceptance':'complete float32 bytes exactly equal','retained_audio':False},
            'runtime_build':identity(ROOT/'sdk-build.json'),'compiled_runtime':json.loads((ROOT/'sdk-build.json').read_text())['runtime'],
            'capture_tools':{'package':toolchain(),'python':sys.executable,'dsp_lab_module':dsp_lab.__file__,'hosts_sha256':sha256(dsp_lab.hosts.__file__),'signals_sha256':sha256(dsp_lab.signals.__file__)},
            'source_recipe_origin':identity(Path('/private/tmp/voxshift-budget36/consumer-exact36/native_exact36.py')),
            'libraries':identities,'fixture_plan':identity(OLD/'plan35-f391.json'),'fixture_source':identity(OLD/'practical35.py'),
            'probe_source':identity(OLD/'lifecycle35_probe.cpp'),
            'host_source':identity(Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/scripts/host-sim/host_sim.cpp')),
            'driver_sha256':sha256(__file__),'cases':[]}
    write(record);scratch_path=None
    try:
        with audio_workspace() as scratch:
            scratch_path=scratch;record['owned_probe_workspace']=str(scratch)
            probe=scratch/'lifecycle35-native'
            command=['/private/tmp/voxshift-interleave30-published-env/bin/c++','-std=c++17','-O2',
                     '-I/private/tmp/voxshift-budget36/dsp-lab/src/dsp_lab/include',str(OLD/'lifecycle35_probe.cpp'),'-o',str(probe)]
            built=subprocess.run(command,capture_output=True,text=True,timeout=120)
            record['probe_build']={'actual_argv':list(built.args),'returncode':built.returncode,'stdout':built.stdout,'stderr':built.stderr}
            built.check_returncode();record['probe_build']['binary_sha256']=sha256(probe);write(record)
            for case in cases:
                print('START '+case['id'],flush=True)
                data=reference=output=None
                with audio_workspace() as case_scratch:
                    try:
                        if case.get('source_kind')=='shared-normal-noise':
                            data=normal_noise(case['standard_deviation'],(case['frames'],2),seed=case['seed']).astype('<f4')
                        else:
                            data=factory.source(case);assert factory.digest(data)==case['generated_input_sha256']
                        assert data.shape==(case['frames'],2) and np.isfinite(data).all()
                        case_record={'case':case,'input_sha256':factory.digest(data),'rows':[]}
                        controls=fp=None
                        for role,library in libraries.items():
                            assert identity(library)==identities[role]
                            metadata=case_scratch/(role+'.json')
                            argv=[str(probe),str(library),'44100','128',str(metadata),str(case['pitch']),str(case['formant']),case['kind'],str(case['event_callback']),str(case['end_callback']),str(case['nominal_elapsed_idle_seconds']),'0','0']
                            output=render_float32(argv,data,timeout=125);meta=json.loads(metadata.read_text())
                            assert meta['status']=='completed' and len(output)==case['frames'] and np.isfinite(output).all() and meta['latency_samples']==0
                            row={'role':role,'actual_argv':argv,'output_sha256':factory.digest(output),'frames':len(output),'bytes':output.nbytes,
                                 'raw_metadata_sha256_before_cleanup':sha256(metadata),'controls':meta['controls'],'fp_environment':meta['fp_environment'],
                                 'latency_samples':meta['latency_samples'],'finite':True,'callbacks':meta['callbacks']}
                            if reference is None:
                                reference=output;controls=meta['controls'];fp=meta['fp_environment']
                            else:
                                row['same_controls_and_caller_fp']=meta['controls']==controls and meta['fp_environment']==fp
                                row['complete_bytes_exact']=output.astype('<f4').tobytes()==reference.astype('<f4').tobytes()
                                assert row['same_controls_and_caller_fp'] and row['complete_bytes_exact'],case['id']
                            case_record['rows'].append(row);output=None
                        record['cases'].append(case_record);write(record)
                    finally:
                        data=reference=output=None
                record['cases'][-1]['owned_case_workspace_removed']=not case_scratch.exists();write(record)
                print('PASS '+case['id'],flush=True)
            assert {k:identity(v) for k,v in libraries.items()}==identities
            assert len(record['cases'])==17 and all(c['rows'][1]['complete_bytes_exact'] for c in record['cases'])
        record['status']='passed_all17_complete_sdk_output_cases_exact'
    except BaseException as error:
        record.update(status='failed_retained',error=repr(error));raise
    finally:
        record.update(ended_unix=time.time(),owned_probe_workspace_removed=scratch_path is not None and not scratch_path.exists(),
                      cleanup='All generated synthetic input/output arrays released case-by-case; probe executable and incidental raw timing metadata removed with DSP Lab audio_workspace. Only hashes, exactness, controls, FP and source/argv receipts retained.')
        write(record)

if __name__=='__main__':main()
