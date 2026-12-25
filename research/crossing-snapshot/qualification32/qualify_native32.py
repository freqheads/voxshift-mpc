"""Isolated, bounded current30 snapshot32 correctness; no hosts or timing."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parent
Q = Path('/private/tmp/voxshift-interleave30-qualification')


def main():
    path = ROOT/'native-receipt32.json'
    if path.exists():
        raise FileExistsError(path)
    binding = json.loads((Q/'source-binding30.json').read_text())
    assert toolchain() == binding['dsp_lab']
    for item in binding['compiler_files'].values():
        assert sha256(item['path']) == item['sha256'], item['path']
    assert {p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')} == binding['shared_headers']
    source = Path(binding['source_roots']['current'])
    assert {p.name:sha256(p) for p in source.iterdir() if p.is_file()} == binding['source_files']['current']
    os.environ['PATH'] = binding['environment_bin'] + os.pathsep + os.environ['PATH']
    compiler = binding['native_cxx_launch']
    assert subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip() == binding['mac_sdk']
    assert subprocess.check_output([compiler,'--version'],text=True) == binding['tool_versions']['native_cxx_version_stdout']
    definitions = json.loads((Q/'composition30-candidate5.json').read_text())
    assert len(definitions) == 27 and definitions == binding['definitions']['candidate']
    flags = ['-std=c++17','-O2',*['-D'+key+'='+str(value) for key,value in definitions.items()]]
    tests = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/tests')
    receipt = {'status':'running_correctness_only','dsp_lab':toolchain(),
        'source_binding30_sha256':sha256(Q/'source-binding30.json'),
        'compiler_files':binding['compiler_files'],'definitions':definitions,
        'sources':{str(p):sha256(p) for p in [Path(__file__),ROOT/'qualification_trace32.cpp',
            ROOT/'crossing_snapshot_trace32.cpp',ROOT/'candidate/AdaptiveVoiceTracker.h',
            tests/'realtime_lifecycle_probe.cpp']},'cohorts':[],
        'scope':'Named fields/all8 crossing candidates/published curves/directed clocks/FP/layout/allocation. No whole-engine audio or SDK/CPU admission.'}
    write_json(path,receipt)
    workspace = None
    try:
        with audio_workspace() as owned:
            workspace = owned
            original, proposal = owned/'original', owned/'proposal'
            shutil.copytree(source,original);shutil.copytree(source,proposal)
            shutil.copyfile(ROOT/'candidate/AdaptiveVoiceTracker.h',proposal/'AdaptiveVoiceTracker.h')
            tail = [tests,ROOT,get_include()]
            pairs = [('literal-original-to-flag0','production',0,original,proposal,0)]
            pairs += [('flag0-to-flag1',contraction,fz,proposal,proposal,1)
                      for contraction in ('production','off') for fz in (0,1)]
            for name, contraction, fz, ref, cand, candidate_flag in pairs:
                shared_flags = flags + ([] if contraction == 'production' else ['-ffp-contract=off'])
                reference_flags = shared_flags + ['-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT=0']
                candidate_flags = shared_flags + ['-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT='+str(candidate_flag)]
                print('Comparing',name,contraction,'FZ'+str(fz),flush=True)
                result = compare_programs(ROOT/'qualification_trace32.cpp',[ref,*tail],[cand,*tail],
                    compiler=compiler,flags=reference_flags,candidate_flags=candidate_flags,
                    arguments=[str(fz)],timeout=120)
                receipt['cohorts'].append({'name':name,'contraction':contraction,'fz':fz,
                    'rates':[8000,44100,48000,96000,192000],
                    'actual_compile_and_run_exits_zero_via_check_true':True,'comparison':result})
                write_json(path,receipt)
                if not result['equal']:
                    raise ValueError('Exact source/state/FP trace mismatch; stop without candidate tuning')
        receipt['status']='passed_declared_native_trace_scope'
        receipt['all_five_comparisons_exact']=len(receipt['cohorts'])==5
    except Exception as error:
        receipt.update(status='failed_retained',error_type=type(error).__name__,error=str(error))
        if isinstance(error,subprocess.CalledProcessError):
            receipt['failed_command'] = list(map(str,error.cmd))
            receipt['failed_returncode'] = error.returncode
            receipt['failed_stdout'] = error.stdout.decode(errors='replace') if isinstance(error.stdout,bytes) else error.stdout
            receipt['failed_stderr'] = error.stderr.decode(errors='replace') if isinstance(error.stderr,bytes) else error.stderr
        raise
    finally:
        receipt['owned_workspace_removed'] = workspace is None or not workspace.exists()
        receipt['frozen_source14_unchanged'] = {p.name:sha256(p) for p in source.iterdir() if p.is_file()} == binding['source_files']['current']
        receipt['installed59_headers_unchanged'] = {p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')} == binding['shared_headers']
        write_json(path,receipt)
    print(path,flush=True)


if __name__=='__main__':
    main()
