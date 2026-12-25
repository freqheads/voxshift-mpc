"""SOURCE RECIPE ONLY. Root review and quiet-window END precede execution.

Build exact current14 partners under both original27-definition compositions.
DSP Lab owns SDK/toolchain integration; only isolated fixture sources/maps differ.
"""
from pathlib import Path
import contextlib
import importlib.util
import json
import os
import shutil
import sys
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json

OUT=Path(__file__).resolve().parent
PIN='000e7576c145216fbe9337f85f4b565112726754'


def main():
    package=toolchain()
    assert package['source_commit']==PIN and not package.get('editable_install')
    assert importlib.util.find_spec('ziglang') is not None,'Use the existing pinned interpreter with Zig; no automatic bootstrap'
    binding_path=OUT/'source-binding-cold-stage02.json'
    binding=json.loads(binding_path.read_text())
    assert binding['shared_pin']==PIN and binding['dsp_lab']==package
    manifest_path=OUT/'preparation-manifest-cold-stage02.json'
    freeze=json.loads(manifest_path.read_text())
    for name,entry in freeze['files'].items():
        assert sha256(OUT/name)==entry['sha256'],'Prepared artifact changed: '+name
    headers={p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))}
    assert len(headers)==59 and headers==binding['installed_shared_headers']
    assert sha256(binding['sdk_builder']['path'])==binding['sdk_builder']['sha256']
    assert sha256(binding['SDK_framework']['path'])==binding['SDK_framework']['sha256']
    assert sha256(binding['sdk_exports_map']['path'])==binding['sdk_exports_map']['sha256']
    assert sha256(binding['host_source']['path'])==binding['host_source']['sha256']
    for entry in binding['sdk_script_files'].values():
        assert sha256(entry['path'])==entry['sha256']
    receipt=OUT/'build-cold-stage02.json'
    assert not receipt.exists()
    record={'schema':'voxshift-cold-stage02-build-v1','status':'building','dsp_lab':package,
            'source_binding':{'path':str(binding_path),'sha256':sha256(binding_path)},
            'preparation_manifest':{'path':str(manifest_path),'sha256':sha256(manifest_path)},
            'shared_headers':headers,'projects':{},'diagnostic_only':True,
            'production_cpu_admission':False,'builder_recipe_sha256':sha256(Path(__file__))}
    (OUT/'dependencies').mkdir(exist_ok=False)
    try:
        for composition in ('full26','fft27'):
            definitions_path=OUT/('composition-'+composition+'-cold-stage02.json')
            selected=json.loads(definitions_path.read_text())
            assert len(selected)==27
            expected=(2,1) if composition=='full26' else (3,0)
            assert (selected['VOXSHIFT_RESEARCH_PITCH_BACKEND'],selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP'])==expected
            for role in ('uninstrumented','instrumented'):
                source=OUT/'source'/role/'src'
                assert {p.name:sha256(p) for p in source.iterdir() if p.is_file()}==binding['source_roles'][role]
                sdk=OUT/'sdk'/role
                assert (sdk/'scripts/build.py').resolve()==Path(binding['sdk_builder']['path']).resolve()
                expected_map=Path(binding['sdk_exports_map']['path']).read_text()
                if role=='instrumented':expected_map=expected_map.replace('VSTPluginMain;','VSTPluginMain; voxshiftColdStage02Drain;',1)
                assert (sdk/'scripts/exports.map').read_text()==expected_map
                key=composition+'-'+role
                project=OUT/'projects'/composition/role
                project.mkdir(parents=True,exist_ok=False)
                shutil.copytree(source,project/'src')
                shutil.copyfile(OUT/'plugin.json',project/'plugin.json')
                os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'caches'/(key+'-global'))
                os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'caches'/(key+'-local'))
                log_path=OUT/(key+'-build-cold-stage02.log')
                entry=record['projects'][key]={'path':str(project),'role':role,'composition':composition,
                    'source14':binding['source_roles'][role],'definitions':selected,
                    'definitions_file':{'path':str(definitions_path),'sha256':sha256(definitions_path)},
                    'sdk_view':str(sdk),'export_map':{'path':str(sdk/'scripts/exports.map'),'sha256':sha256(sdk/'scripts/exports.map')}}
                write_json(receipt,record)
                with log_path.open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                    result=run_mpc_build(sdk,[str(project),'--target','arm64','--toolchain','zig',
                        '--native-toolchain','system','--zig',sys.executable,'--no-presets','--no-ui','--no-validate','--verbose'],
                        extra_flags=['-D'+key+'='+str(value) for key,value in selected.items()],
                        target_flags={target:(['-I'+str(OUT)] if role=='instrumented' else [])+
                            ['-MD','-MF',str(OUT/'dependencies'/(key+'-'+target+'.d'))] for target in ('native','arm64')})
                entry['returncode']=result
                entry['build_log']={'path':str(log_path),'sha256':sha256(log_path)}
                write_json(receipt,record)
                assert result==0
                binaries=[p for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')]
                assert len(binaries)==2
                entry['binaries']={str(p.relative_to(project)):sha256(p) for p in sorted(binaries)}
                assert {p.name:sha256(p) for p in (project/'src').iterdir() if p.is_file()}==binding['source_roles'][role]
                write_json(receipt,record)
        record['status']='built-no-capture-no-timing'
        write_json(receipt,record)
    except Exception as error:
        record.update(status='failed-retained',error=repr(error))
        write_json(receipt,record)
        raise


if __name__=='__main__':main()
