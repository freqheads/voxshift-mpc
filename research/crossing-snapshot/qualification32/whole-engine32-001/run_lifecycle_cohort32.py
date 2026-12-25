"""Run one unchanged maintained lifecycle method cohort with bound source32 setup."""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

HERE=Path(__file__).resolve().parent
Q=Path('/private/tmp/voxshift-interleave30-qualification')
CONSUMER=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--role',choices=('unpatched','patched0','patched1'),required=True)
    parser.add_argument('--contraction',choices=('production','off'),required=True)
    args=parser.parse_args()
    name=args.role+'-'+args.contraction
    destination=HERE/('lifecycle-'+name)
    if destination.exists():raise FileExistsError(destination)
    status_path=HERE/('lifecycle-'+name+'-process.json')
    if status_path.exists():raise FileExistsError(status_path)
    binding=json.loads((Q/'source-binding30.json').read_text())
    native=json.loads((HERE.parent/'native-receipt32.json').read_text())
    assert all(sha256(path)==digest for path,digest in native['sources'].items())
    assert toolchain()==binding['dsp_lab']
    for row in binding['compiler_files'].values():assert sha256(row['path'])==row['sha256']
    assert {p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}==binding['shared_headers']
    source=Path(binding['source_roots']['current'])
    assert {p.name:sha256(p) for p in source.iterdir() if p.is_file()}==binding['source_files']['current']
    definitions=json.loads((Q/'composition30-candidate5.json').read_text())
    assert len(definitions)==27 and definitions==binding['definitions']['candidate']
    compiler=binding['native_cxx_launch']
    os.environ['PATH']=binding['environment_bin']+os.pathsep+os.environ['PATH']
    os.environ['CXX']=compiler
    assert subprocess.check_output([compiler,'--version'],text=True)==binding['tool_versions']['native_cxx_version_stdout']
    if args.role!='unpatched':
        for contraction in ('production','off'):
            prior=json.loads((HERE/('lifecycle-unpatched-'+contraction+'-process.json')).read_text())
            if prior.get('all_eight_methods_passed') is not True:
                raise ValueError('Unpatched baseline applicability has not passed both recipes')
    original_py=CONSUMER/'tests/test_realtime_lifecycle.py'
    module=load(original_py,'snapshot32_bound_lifecycle_'+name.replace('-','_'))
    dependency_parser=load(CONSUMER/'tests/throughput_runtime.py','snapshot32_maintained_dependency_parser')
    plan=json.loads((HERE/'lifecycle-fixed-plan32.json').read_text())
    assert sha256(HERE/'canonical_lifecycle_probe32.cpp')==plan['projected_cpp_sha256']
    receipt={'status':'running','role':args.role,'contraction':args.contraction,
        'dsp_lab':toolchain(),'runner_sha256':sha256(__file__),'definitions':definitions,
        'maintained_python':{'path':str(original_py),'sha256':sha256(original_py)},
        'fixed_plan_sha256':sha256(HERE/'lifecycle-fixed-plan32.json'),
        'all_original_test_methods_and_rate_tuples_retained':True,
        'compiler_files':binding['compiler_files'],'all_eight_methods_passed':False}
    write_json(status_path,receipt)
    owned=None
    lifecycle_scratch=None
    suite_result=None
    try:
        with audio_workspace() as scratch:
            owned=scratch;tree=scratch/'source14'
            shutil.copytree(source,tree)
            if args.role!='unpatched':
                shutil.copyfile(HERE.parent/'candidate/AdaptiveVoiceTracker.h',tree/'AdaptiveVoiceTracker.h')
            # Bind maintained identity checks to this explicit test composition;
            # no fixture, gate or processing method is rewritten.
            module.ENGINE=tree
            module.PROBE=HERE/'canonical_lifecycle_probe32.cpp'
            module.EXPECTED_ENGINE=sha256(tree/'LowLatencyVoiceEngine.h')
            module.EXPECTED_PIN=binding['dsp_lab']['source_commit']
            module.POLICY=dict(module.POLICY,
                engine_sha256=module.EXPECTED_ENGINE,dsp_lab_pin=module.EXPECTED_PIN)
            module.OPTIONS=SimpleNamespace(output=destination)
            flag=int(args.role=='patched1')
            extra=['-D'+key+'='+str(value) for key,value in definitions.items()]
            extra+=['-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT='+str(flag)]
            if args.contraction=='off':extra+=['-ffp-contract=off']

            class BoundLifecycle(module.RealtimeLifecycle):
                @classmethod
                def setUpClass(cls):
                    nonlocal lifecycle_scratch
                    try:
                        super().setUpClass()
                    finally:
                        lifecycle_scratch=getattr(cls,'scratch',None)
                    cls.flags+=extra
                    cls.report['source32_composition']={'role':args.role,
                        'contraction':args.contraction,'full27':definitions,
                        'snapshot_flag':flag,'fixture_setup_projection_sha256':plan['projected_cpp_sha256'],
                        'whole_engine_size':plan['layout']['size'],
                        'whole_engine_alignment':plan['layout']['alignment'],
                        'layout_gate':'Actual C++ static assertions against bound30 native witness',
                        'source14_sha256':{p.name:sha256(p) for p in tree.iterdir() if p.is_file()}}
                    cls.save()

                @classmethod
                def build(cls,forced=False):
                    fresh=forced not in cls.binaries
                    previous=list(cls.flags)
                    dep=cls.scratch/('actual-forced' if forced else 'actual-normal')
                    dep=dep.with_suffix('.d')
                    if fresh:cls.flags+=['-MD','-MF',str(dep)]
                    try:
                        binary=super().build(forced)
                    finally:
                        cls.flags=previous
                    if fresh:
                        cls.report['builds'][-1]['actual_compiled_dependencies_sha256']=dependency_parser.dependencies(dep)
                        cls.report['builds'][-1]['dependency_file_sha256']=sha256(dep)
                        cls.save();dep.unlink()
                    return binary

            suite=unittest.defaultTestLoader.loadTestsFromTestCase(BoundLifecycle)
            assert suite.countTestCases()==8
            suite_result=unittest.TextTestRunner(verbosity=2).run(suite)
            receipt['test_count']=suite_result.testsRun
            receipt['unittest_failures']=[str(case)+'\n'+text for case,text in suite_result.failures]
            receipt['unittest_errors']=[str(case)+'\n'+text for case,text in suite_result.errors]
            receipt['all_eight_methods_passed']=suite_result.wasSuccessful() and suite_result.testsRun==8
            receipt['status']='passed' if receipt['all_eight_methods_passed'] else 'failed_retained_stop'
    except BaseException as error:
        receipt.update(status='failed_retained_stop',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        # unittest does not call tearDownClass after a failed setUpClass.
        if lifecycle_scratch is not None and lifecycle_scratch.exists():
            BoundLifecycle.workspace.__exit__(None,None,None)
        receipt['owned_source14_workspace_removed']=owned is None or not owned.exists()
        receipt['maintained_lifecycle_workspace_removed']=lifecycle_scratch is None or not lifecycle_scratch.exists()
        if destination.exists():
            traces=destination/'traces'
            retained=[]
            if traces.exists():
                for p in sorted(traces.iterdir()):
                    retained.append({'path':str(p),'sha256':sha256(p),'bytes':p.stat().st_size})
                    p.unlink()
                traces.rmdir()
            receipt['scalar_trace_files_hashed_then_removed']=retained
            summary=destination/'summary.json'
            if summary.exists():
                receipt['summary_sha256']=sha256(summary)
        receipt['validated32_sources_unchanged']=all(sha256(p)==h for p,h in native['sources'].items())
        receipt['frozen30_source14_unchanged']={p.name:sha256(p) for p in source.iterdir() if p.is_file()}==binding['source_files']['current']
        receipt['installed59_headers_unchanged']={p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}==binding['shared_headers']
        write_json(status_path,receipt)
    print(status_path,flush=True)
    return 0 if receipt['all_eight_methods_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
