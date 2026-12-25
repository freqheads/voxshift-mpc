"""Build the full startup26 composition with shared cache span traversal.

The candidate uses the same full27 definitions with the shared span-run traversal;
all earlier recipes and artifacts stay immutable. Root binds a fresh shared Git
pin and source receipt before execution. Only full is accepted by this driver.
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
PIN='6dc91ba3e5f86f51a395425db09dfcb7249752be'
COMMON=['VOXSHIFT_STUDIO_RENDERER=0','VOXSHIFT_GUIDED_STEREO_RENDERER=0',
        'VOXSHIFT_RUNTIME_PROFILE=3','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1',
        'VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--composition',choices=('full',),default='full')
    args=parser.parse_args();composition=args.composition
    package=toolchain()
    assert package['source_commit']==PIN and not package.get('editable_install')
    definitions_path=OUT/('composition-definitions26-'+composition+'.json')
    selected=json.loads(definitions_path.read_text())
    definitions={'reference':list(COMMON),'candidate':[f'{k}={v}' for k,v in selected.items()]}
    assert selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==1
    assert selected['VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE']==1
    if composition=='simple':
        assert set(definitions['candidate'])==set(COMMON+['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1'])
    else:
        assert {key:value for key,value in selected.items() if key not in ('VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP','VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE')}==json.loads((OUT/'composition-definitions.json').read_text())
    binding_path=OUT/'source-binding26.json';binding=json.loads(binding_path.read_text())
    sources={'reference':PREVIOUS/'projects/reference/src','candidate':ROOT/'plugins/VoxShift/src'}
    for label,source in sources.items():
        actual={p.name:sha256(p) for p in source.iterdir() if p.is_file()}
        assert len(actual)==14 and actual==binding['source_files'][label],label+' source changed before build'
    receipt=OUT/('build26-'+composition+'.json');assert not receipt.exists()
    kind='paired-session-startup-only' if composition=='simple' else 'prior-full-startup-bounded-magnitude-span-runs'
    contract=('Old17-source paired-session reference versus current14-source paired-session+batched-startup candidate; backend0, all other optional research defaults0.' if composition=='simple' else
              'Old17-source paired-session reference versus current14-source prior full optional composition+batched-startup+bounded-Natural-magnitude candidate with shared span-run cache traversal; explicit fallback only.')
    record={'schema':'voxshift-startup26-gated-build-v1','status':'building','kind':kind,'composition':composition,
        'artifact_contract':contract,'dsp_lab':package,
        'prior_reference_build':{'path':str(PREVIOUS/'build.json'),'sha256':sha256(PREVIOUS/'build.json')},
        'source_binding':{'path':str(binding_path),'sha256':sha256(binding_path)},
        'definitions_file':{'path':str(definitions_path),'sha256':sha256(definitions_path)},
        'shared_headers':{p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))},
        'definitions':definitions,'projects':{},'preparer_sha256':sha256(Path(__file__))}
    assert len(record['shared_headers'])==55,'Published24 header closure changed'
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/('zig26-'+composition+'-global'))
    os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/('zig26-'+composition+'-local'))
    for label in ('reference','candidate'):
        project=OUT/'projects26'/composition/label;project.mkdir(parents=True,exist_ok=False)
        shutil.copytree(sources[label],project/'src')
        shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json',project/'plugin.json')
        record['projects'][label]={'path':str(project),'source_headers':{p.name:sha256(p) for p in sorted((project/'src').glob('*')) if p.is_file()}}
        assert record['projects'][label]['source_headers']==binding['source_files'][label]
        write_json(receipt,record)
        log_path=OUT/(composition+'-'+label+'-build26.log')
        with log_path.open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            result=run_mpc_build(ROOT,[str(project),'--target','arm64','--toolchain','zig',
                '--native-toolchain','system','--zig',sys.executable,'--no-presets','--no-ui','--no-validate','--verbose'],
                extra_flags=['-D'+value for value in definitions[label]],
                target_flags={target:['-MD','-MF',str(OUT/(composition+'-'+label+'24-'+target+'.d'))] for target in ('native','arm64')})
        assert result==0,result
        binaries=[p for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')]
        record['projects'][label]['binaries']={str(p.relative_to(project)):sha256(p) for p in sorted(binaries)}
        assert len(binaries)==2,binaries
        record['projects'][label]['build_log']={'path':str(log_path),'sha256':sha256(log_path)}
        write_json(receipt,record);print(composition,label,'built',flush=True)
    record['status']='built-no-timing';write_json(receipt,record)


if __name__=='__main__':main()
