"""VoxShift-only experimental SDK36 compositions over the frozen SDK34 source."""
from pathlib import Path
import contextlib,json,os,shutil,time,sys
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.workspace import audio_workspace
ROOT=Path('/private/tmp/voxshift-budget36')
OLD=Path('/private/tmp/voxshift-blocked34-sdk-successor')
def inventory(root):
    return {str(p.relative_to(root)):sha256(p) for p in sorted(root.rglob('*')) if p.is_file()}
def main():
    roles=tuple(sys.argv[1:]) or ('zero','aligned')
    assert roles and len(set(roles))==len(roles) and all(x.removesuffix('-final') in ('zero','aligned','nominal') for x in roles)
    prior=json.loads((OLD/'build34.json').read_text())
    source=OLD/'projects34/candidate34/src'
    expected=inventory(source);headers=inventory(get_include())
    record={'schema':'voxshift-budget36-development-build-v1','status':'building','baseline_sdk34_build_sha256':sha256(OLD/'build34.json'),
        'source14':expected,'shared_headers':headers,'tools':toolchain(),'roles':{},'started_unix':time.time(),
        'scope':'Local development source build; no immutable new pin, device action, output qualification or default promotion.'}
    record['builder_sha256']=sha256(__file__)
    out=ROOT/('build36.json' if not sys.argv[1:] else 'build36-'+'-'.join(roles)+'.json');assert not out.exists();write_json(out,record)
    previous={k:os.environ.get(k) for k in ('ZIG_GLOBAL_CACHE_DIR','ZIG_LOCAL_CACHE_DIR')}
    cache=None
    try:
      with audio_workspace() as cache:
        os.environ['ZIG_GLOBAL_CACHE_DIR']=str(cache/'global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(cache/'local')
        for role in roles:
          base_role=role.removesuffix('-final')
          project=ROOT/'projects'/role;sdk=ROOT/'sdk'/role
          project.mkdir(parents=True,exist_ok=False);shutil.copytree(source,project/'src')
          shutil.copyfile(OLD/'projects34/candidate34/plugin.json',project/'plugin.json')
          shutil.copytree(OLD/'sdk/candidate34',sdk,symlinks=True)
          helper=sdk/'.sdk-tools/host_sim';os.utime(helper,None)
          if base_role!='zero':
            p=project/'src/AdaptiveVoiceTracker.h';s=p.read_text();needle='        fullRange_.prepare(y);'
            assert s.count(needle)==1
            grid='nextBlockBoundary' if base_role=='aligned' else 'nominalCadenceAtBlockBoundary'
            s=s.replace(needle,'        fullRange_.prepareWithEstimateGrid(y, dsp_lab::runtime::experimental::BlockedYinEstimateGrid::'+grid+');')
            p.write_text(s)
          definitions=prior['candidate34']['definitions'];flags=['-D'+k+'='+str(v) for k,v in definitions.items()]
          args=[str(project),'--target','arm64','--toolchain','zig','--native-toolchain','system','--zig','/private/tmp/voxshift-interleave30-published-env/bin/python','--no-presets','--no-ui','--no-validate','--verbose']
          deps=ROOT/'dependencies';deps.mkdir(exist_ok=True)
          targets={t:['-MD','-MF',str(deps/(role+'-'+t+'.d'))] for t in ('native','arm64')}
          row={'project':str(project),'sdk_view':str(sdk),'arguments':args,'flags':flags,'target_flags':targets,
               'source14':inventory(project/'src'),'started_unix':time.time()}
          record['roles'][role]=row;write_json(out,record)
          with (ROOT/(role+'-build36.log')).open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            rc=run_mpc_build(sdk,args,extra_flags=flags,target_flags=targets)
          row.update(returncode=rc,ended_unix=time.time());assert rc==0
          row['artifacts']={str(p.relative_to(project)): {'sha256':sha256(p),'bytes':p.stat().st_size} for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')}
          assert len(row['artifacts'])==2
          actual=json.loads((project/'build/params.json').read_text());old=json.loads((OLD/'projects34/candidate34/build/params.json').read_text())
          assert actual==old and len(actual['params'])==13 and actual['numPrograms']==7
          after_headers=inventory(get_include())
          assert row['source14']==inventory(project/'src') and all(after_headers[k]==v for k,v in headers.items()) and expected==inventory(source)
          row['metadata13_programs7_exact']=True;write_json(out,record)
      record['status']='built_two_development_compositions'
    except BaseException as error:
      record.update(status='failed_retained',error=repr(error));raise
    finally:
      for key,value in previous.items():
        if value is None:os.environ.pop(key,None)
        else:os.environ[key]=value
      record.update(ended_unix=time.time(),compiler_cache_removed=cache is not None and not cache.exists());write_json(out,record)
if __name__=='__main__':main()
