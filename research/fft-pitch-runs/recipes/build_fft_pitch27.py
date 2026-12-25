"""Build the explicit dev27 experimental FFT-pitch composition.

Source-only recipe: root binds the immutable published27 pin before execution.
Original17-source COMMON5 reference and current14 candidate use the unchanged
dev25 SDK/production compiler policies; all outputs are separate.
"""
from pathlib import Path
import argparse
import contextlib
import json
import os
import shutil
import sys
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT=Path('/private/tmp/voxshift-rolling-startup')
OUT=Path(__file__).resolve().parent
PREVIOUS=Path('/private/tmp/voxshift-pitch-band-cpu')
PIN='000e7576c145216fbe9337f85f4b565112726754'
COMMON=['VOXSHIFT_STUDIO_RENDERER=0','VOXSHIFT_GUIDED_STEREO_RENDERER=0',
        'VOXSHIFT_RUNTIME_PROFILE=3','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1',
        'VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--composition',choices=('full',),default='full')
    args=parser.parse_args();composition=args.composition
    package=toolchain()
    assert not PIN.startswith('PENDING_') and package['source_commit']==PIN and not package.get('editable_install')
    definitions_path=OUT/('composition-definitions27-'+composition+'.json')
    selected=json.loads(definitions_path.read_text())
    definitions={'reference':list(COMMON),'candidate':[f'{k}={v}' for k,v in selected.items()]}
    assert len(selected)==27 and selected['VOXSHIFT_RESEARCH_PITCH_BACKEND']==3
    assert selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==0
    assert selected['VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE']==1
    binding_path=OUT/'source-binding27.json';binding=json.loads(binding_path.read_text())
    assert binding['schema']=='voxshift-startup27-fft-pitch-source-binding-v1' and binding['shared_pin']==PIN and binding['dsp_lab']==package
    policy_path=OUT/'fft-pitch-trial-policy27.json';policy=json.loads(policy_path.read_text())
    assert selected==policy['compile_definitions']==binding['compositions']['full']['definitions']
    assert binding['candidate_backend']['policy_source']=={'path':str(policy_path),'sha256':sha256(policy_path)}
    assert binding['candidate_backend']['configured_guard_policy']==policy['algorithm_guard_policy']
    sources={'reference':PREVIOUS/'projects/reference/src','candidate':ROOT/'plugins/VoxShift/src'}
    for label,source in sources.items():
        actual={p.name:sha256(p) for p in source.iterdir() if p.is_file()}
        assert len(actual)==14 and actual==binding['source_files'][label],label+' source changed before build'
    receipt=OUT/('build27-'+composition+'.json');assert not receipt.exists()
    kind='prior-full-composition-with-experimental-fft-pitch'
    contract='Original17-source COMMON5 paired-session reference freshly built with shared27 versus current14-source full27 experimental FFT-pitch backend3 candidate; batched startup0; explicit diagnostic opt-in only.'
    record={'schema':'voxshift-startup27-gated-build-v1','status':'building','kind':kind,'composition':composition,
        'artifact_contract':contract,'dsp_lab':package,'candidate_backend':binding['candidate_backend'],
        'prior_reference_build':{'path':str(PREVIOUS/'build.json'),'sha256':sha256(PREVIOUS/'build.json')},
        'source_binding':{'path':str(binding_path),'sha256':sha256(binding_path)},
        'definitions_file':{'path':str(definitions_path),'sha256':sha256(definitions_path)},
        'shared_headers':{p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))},
        'definitions':definitions,'projects':{},'preparer_sha256':sha256(Path(__file__))}
    assert len(record['shared_headers'])==59 and record['shared_headers']==binding['shared_headers'],'Published27 header closure changed'
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/('zig27-'+composition+'-global'))
    os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/('zig27-'+composition+'-local'))
    for label in ('reference','candidate'):
        project=OUT/'projects27'/composition/label;project.mkdir(parents=True,exist_ok=False)
        shutil.copytree(sources[label],project/'src')
        shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json',project/'plugin.json')
        record['projects'][label]={'path':str(project),'source_headers':{p.name:sha256(p) for p in sorted((project/'src').glob('*')) if p.is_file()}}
        assert record['projects'][label]['source_headers']==binding['source_files'][label]
        write_json(receipt,record)
        log_path=OUT/(composition+'-'+label+'-build27.log')
        with log_path.open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            result=run_mpc_build(ROOT,[str(project),'--target','arm64','--toolchain','zig',
                '--native-toolchain','system','--zig',sys.executable,'--no-presets','--no-ui','--no-validate','--verbose'],
                extra_flags=['-D'+value for value in definitions[label]],
                target_flags={target:['-MD','-MF',str(OUT/(composition+'-'+label+'27-'+target+'.d'))] for target in ('native','arm64')})
        assert result==0,result
        binaries=[p for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')]
        record['projects'][label]['binaries']={str(p.relative_to(project)):sha256(p) for p in sorted(binaries)}
        assert len(binaries)==2,binaries
        record['projects'][label]['build_log']={'path':str(log_path),'sha256':sha256(log_path)}
        write_json(receipt,record);print(composition,label,'built',flush=True)
    record['status']='built-no-timing';write_json(receipt,record)


if __name__=='__main__':main()
