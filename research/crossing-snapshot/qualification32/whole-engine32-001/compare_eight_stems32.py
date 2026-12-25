"""Four source32 whole-engine comparisons using the unchanged maintained fixture."""
from pathlib import Path
import importlib.util
import json
import os
import shutil
import subprocess
from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
Q=Path('/private/tmp/voxshift-interleave30-qualification')
CONSUMER=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')


def main():
    out=HERE/'eight-stem-receipt32.json'
    if out.exists():raise FileExistsError(out)
    binding=json.loads((Q/'source-binding30.json').read_text())
    native=json.loads((PARENT/'native-receipt32.json').read_text())
    assert all(sha256(path)==digest for path,digest in native['sources'].items())
    assert toolchain()==binding['dsp_lab']
    for row in binding['compiler_files'].values():assert sha256(row['path'])==row['sha256']
    assert {p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}==binding['shared_headers']
    source=Path(binding['source_roots']['current'])
    assert {p.name:sha256(p) for p in source.iterdir() if p.is_file()}==binding['source_files']['current']
    definitions=json.loads((Q/'composition30-candidate5.json').read_text())
    assert len(definitions)==27 and definitions==binding['definitions']['candidate']
    expected={'VOXSHIFT_TEST_EXPECT_STUDIO':0,'VOXSHIFT_TEST_EXPECT_PROFILE':3,
              'VOXSHIFT_TEST_EXPECT_PAIRED':1,'VOXSHIFT_TEST_EXPECT_SESSION':1,
              'VOXSHIFT_TEST_EXPECT_PERIODIC':0}
    flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic']
    flags+=['-D'+key+'='+str(value) for key,value in {**definitions,**expected}.items()]
    compiler=binding['native_cxx_launch']
    os.environ['PATH']=binding['environment_bin']+os.pathsep+os.environ['PATH']
    assert subprocess.check_output([compiler,'--version'],text=True)==binding['tool_versions']['native_cxx_version_stdout']
    assert subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()==binding['mac_sdk']
    probe=CONSUMER/'tests/throughput_runtime_probe.cpp'
    adapter=CONSUMER/'tests/throughput_runtime.py'
    spec=importlib.util.spec_from_file_location('snapshot32_maintained_throughput_adapter',adapter)
    maintained=importlib.util.module_from_spec(spec);spec.loader.exec_module(maintained)
    receipt={'status':'running','dsp_lab':toolchain(),'definitions':definitions,
        'fixture_expected_definitions':expected,'compiler_files':binding['compiler_files'],
        'probe':{'path':str(probe),'sha256':sha256(probe)},
        'reused_dependency_parser':{'path':str(adapter),'sha256':sha256(adapter)},
        'runner_sha256':sha256(__file__),'native_receipt_sha256':sha256(PARENT/'native-receipt32.json'),
        'comparisons':[],
        'fixed_plan':{'rates':[44100,48000],'stereo_cases':5,'case_count':10,
            'reset_passes_per_case':2,'reference_partition':1,'candidate_partition':128,
            'expected_frames_processed':184200,'expected_output_bytes':7368000,
            'stream':'Eight complete per-frame stems followed by left/right audible output; no framing, fitting or cropping changes.',
            'fixture_source_changed':False,
            'scope':'Common stereo/control/NaNInf/reset/silence-tail emitted-stream preservation; not SDK, wrapper, CPU or natural audio admission.'}}
    write_json(out,receipt)
    owned=None
    try:
        with audio_workspace() as scratch:
            owned=scratch
            original,patched=scratch/'original14',scratch/'snapshot32-14'
            shutil.copytree(source,original);shutil.copytree(source,patched)
            shutil.copyfile(PARENT/'candidate/AdaptiveVoiceTracker.h',patched/'AdaptiveVoiceTracker.h')
            for contraction in ('production','off'):
                for bridge in ('unpatched-to-patched-flag0','flag0-to-flag1'):
                    label=contraction+'-'+bridge
                    left=original if bridge.startswith('unpatched') else patched
                    value=0 if bridge.startswith('unpatched') else 1
                    deps=[scratch/(label+'-'+role+'.d') for role in ('reference','candidate')]
                    common=flags+([] if contraction=='production' else ['-ffp-contract=off'])
                    ref_flags=common+['-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT=0','-DVOXSHIFT_TEST_BLOCK=1','-MD','-MF',str(deps[0])]
                    cand_flags=common+['-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT='+str(value),'-DVOXSHIFT_TEST_BLOCK=128','-MD','-MF',str(deps[1])]
                    print('Comparing eight stems',label,flush=True)
                    result=compare_programs(probe,[left,get_include()],[patched,get_include()],
                        compiler=compiler,flags=ref_flags,candidate_flags=cand_flags,timeout=180)
                    for variant,dep in zip(result['variants'],deps):
                        variant['functional']=json.loads(variant['stderr'])
                        f=variant['functional']
                        assert (f['passed'] is True and f['cases']==10 and f['reset_passes_per_case']==2
                            and f['modelled_cases']==20 and f['frames_processed']==184200
                            and variant['bytes']==7368000 and f['renderer']=='rolling'
                            and f['profile']==3 and f['paired_real_fft']==1 and f['cached_read_session']==1)
                        variant['actual_compile_and_run_exit_zero_via_check_true']=True
                        variant['compiled_dependencies_sha256']=maintained.dependencies(dep)
                        assert str(probe.resolve()) in variant['compiled_dependencies_sha256']
                        variant['dependency_file_sha256']=sha256(dep)
                        dep.unlink()
                    receipt['comparisons'].append({'label':label,'result':result})
                    write_json(out,receipt)
                    if not result['equal']:raise ValueError('Whole-engine output/stem stream changed; stop without tuning')
        receipt['status']='passed_four_complete_output_eight_stem_comparisons'
        receipt['passed']=len(receipt['comparisons'])==4
    except BaseException as error:
        receipt.update(status='failed_retained',passed=False,error_type=type(error).__name__,error=str(error))
        if isinstance(error,subprocess.CalledProcessError):
            receipt['failed_child']={'argv':list(map(str,error.cmd)),'returncode':error.returncode,
                'stdout':repr(error.stdout),'stderr':repr(error.stderr)}
        raise
    finally:
        receipt['owned_workspace_removed']=owned is None or not owned.exists()
        receipt['fixture_source_unchanged']=sha256(probe)==receipt['probe']['sha256']
        receipt['validated32_sources_unchanged']=all(sha256(p)==h for p,h in native['sources'].items())
        receipt['frozen30_source14_unchanged']={p.name:sha256(p) for p in source.iterdir() if p.is_file()}==binding['source_files']['current']
        receipt['installed59_headers_unchanged']={p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}==binding['shared_headers']
        write_json(out,receipt)
    print(out,flush=True)


if __name__=='__main__':main()
