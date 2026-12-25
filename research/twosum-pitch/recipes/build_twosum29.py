"""Build separate study29 original17 COMMON5 reference and exact27 selector4 candidate.
Future root execution only; production SDK O2/A55 policies unchanged.
"""
from pathlib import Path
import argparse,contextlib,json,os,shutil,sys
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.provenance import sha256,write_json
from twosum29_policy import PIN,OUT,STUDY,bound
ROOT=Path('/private/tmp/voxshift-rolling-twosum29')
COMMON=['VOXSHIFT_STUDIO_RENDERER=0', 'VOXSHIFT_GUIDED_STEREO_RENDERER=0', 'VOXSHIFT_RUNTIME_PROFILE=3', 'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1', 'VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1']
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--composition',choices=('full',),default='full');args=parser.parse_args()
    binding,package=bound()
    selected=json.loads((OUT/'composition-definitions29-full.json').read_text())
    definitions={'reference':list(COMMON),'candidate':[f'{k}={v}' for k,v in selected.items()]}
    assert definitions['reference']==binding['reference_definitions']
    receipt=OUT/'build29-full.json';assert not receipt.exists()
    record={'schema':'voxshift-twosum29-gated-build-v1','status':'building','study':STUDY,'kind':'prior-full26-selector4-deferred8-startup1','composition':'full',
        'artifact_contract':'Original17-source COMMON5 fresh shared29 reference versus frozen guardfix01 current14 full26-selector4/startup1 candidate; exact27 definitions and ordinary Prepared/Paired render path. Production SDK -O2 Cortex-A55/contraction/FZ unchanged.',
        'dsp_lab':package,'candidate_backend':binding['candidate_backend'],'prior_reference_build':binding['bound_inputs']['original17_build'],
        'source_binding':{'path':str(OUT/'source-binding29.json'),'sha256':sha256(OUT/'source-binding29.json')},
        'definitions_file':{'path':str(OUT/'composition-definitions29-full.json'),'sha256':sha256(OUT/'composition-definitions29-full.json')},
        'definitions':definitions,'shared_headers':binding['shared_headers'],'projects':{},'preparer_sha256':sha256(Path(__file__))}
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig29-full-global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig29-full-local')
    for label in ('reference','candidate'):
        bound()
        project=OUT/'projects29/full'/label;project.mkdir(parents=True,exist_ok=False)
        shutil.copytree(binding['source_roots'][label],project/'src')
        shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json',project/'plugin.json')
        record['projects'][label]={'path':str(project),'source_headers':{p.name:sha256(p) for p in sorted((project/'src').iterdir()) if p.is_file()}}
        assert record['projects'][label]['source_headers']==binding['source_files'][label]
        write_json(receipt,record)
        log_path=OUT/('full-'+label+'-build29.log')
        with log_path.open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            result=run_mpc_build(ROOT,[str(project),'--target','arm64','--toolchain','zig','--native-toolchain','system','--zig',sys.executable,'--no-presets','--no-ui','--no-validate','--verbose'],
                extra_flags=['-D'+value for value in definitions[label]],target_flags={target:['-MD','-MF',str(OUT/('full-'+label+'29-'+target+'.d'))] for target in ('native','arm64')})
        record['projects'][label]['returncode']=result
        record['projects'][label]['build_log']={'path':str(log_path),'sha256':sha256(log_path)}
        write_json(receipt,record);assert result==0,result
        binaries=[p for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')]
        record['projects'][label]['binaries']={str(p.relative_to(project)):sha256(p) for p in sorted(binaries)}
        assert len(binaries)==2,binaries
        write_json(receipt,record);print(STUDY,label,'built',flush=True)
    record['status']='built-no-timing';write_json(receipt,record)
if __name__=='__main__':main()
