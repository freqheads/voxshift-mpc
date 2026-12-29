"""Opt-in rolling-engine model re-entry regression, synthetic inputs only.

Run with --output NEW_DIRECTORY using the declared immutable DSP Lab tools.
Import/discovery and --help do not load DSP Lab, native resources or signals.
POSIX execution requires a C++17 compiler. No CPU or hardware claim is made.
"""
from pathlib import Path
import argparse
import json
import os
import platform
import re
import shlex
import shutil
import signal
import time

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'plugins/VoxShift/src'
PROBE=ROOT/'tests/realtime_reentry_probe.cpp'
TOOLS_PIN='3160e600016fb92effabd4c3dd222598dac817c8'
RATES=(44100,48000)
CASE_IDS=('full-boundary','partial-boundary','tiny-partial-boundary',
    'valid-cycle-zero-weight','valid-cycle-full-weight','partial-tick',
    'tiny-partial-tick','shifted-reentry','neutral-reentry','mix0-reentry',
    'bypass-reentry','legacy-path')
RAW_ROUTES={'neutral-reentry','mix0-reentry','bypass-reentry'}
# Explicit plugin composition: shared arithmetic policy is not selected by
# locating another checkout, an old report or a generated research build.
ROLLING_FLAGS=(
    '-DVOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA=1',
    '-DVOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE=1',
    '-DVOXSHIFT_RESEARCH_SETTLED_GENERATION_READS=0',
    '-DVOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY=0',
    '-DVOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR=0',
    '-DVOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS=0',
    '-DVOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION=0',
    '-DVOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION=2',
    '-DVOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY=1',
    '-DVOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS=1',
    '-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6',
    '-DVOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE=1',
    '-DVOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE=1',
    '-DVOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE=1',
    '-DVOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS=1',
    '-DVOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE=1',
    '-DVOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP=1',
    '-DVOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO=1',
    '-DVOXSHIFT_STUDIO_RENDERER=0',
    '-DVOXSHIFT_GUIDED_STEREO_RENDERER=0',
    '-DVOXSHIFT_RUNTIME_PROFILE=3',
    '-DVOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1',
    '-DVOXSHIFT_RESEARCH_CACHED_READ_SESSION=1',
    '-DVOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT=0',
    '-DVOXSHIFT_RESEARCH_CERTIFIED_PERIODIC=0',
    '-DVOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1',
    '-DVOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE=1',
    '-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT=1',
    '-DVOXSHIFT_HOST_PROFILE=0',
    '-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0',
    '-DVOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO=1',
    '-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1',
)

def need(condition,message):
    if not condition:raise ValueError(message)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--runtime-include',type=Path,
        help='Explicit DSP Lab include root; requires --runtime-source-commit')
    parser.add_argument('--runtime-source-commit',
        help='Full lowercase40-hex runtime source revision; requires --runtime-include')
    args=parser.parse_args()
    need((args.runtime_include is None)==(args.runtime_source_commit is None),
        '--runtime-include and --runtime-source-commit must be supplied together')
    if args.runtime_source_commit is not None:
        need(re.fullmatch('[0-9a-f]{40}',args.runtime_source_commit) is not None,
            'Runtime source commit must be a complete lowercase40-hex revision')
    need(os.name=='posix','This opt-in native regression requires POSIX process/resource support')
    import resource
    from dsp_lab.cpp import get_include
    from dsp_lab.provenance import sha256,toolchain,write_json
    from dsp_lab.workspace import audio_workspace,run_case

    package=toolchain()
    need(not package.get('editable_install') and package.get('source_commit')==TOOLS_PIN,
        'Use immutable DSP Lab tools commit '+TOOLS_PIN+' in this interpreter')
    compiler=shutil.which(os.environ.get('CXX','c++'))
    need(compiler is not None,'C++17 compiler not found; set CXX or install a compiler')
    override=args.runtime_include is not None
    include=(args.runtime_include if override else get_include()).resolve(strict=True)
    need(include.is_dir() and (include/'dsp_lab').is_dir(),'Selected include root must contain dsp_lab headers')
    runtime=dict(include=str(include),source_commit=args.runtime_source_commit if override else TOOLS_PIN,
        origin='explicit_runtime_override' if override else 'installed_tools_package_headers',
        commit_is_operator_declaration=override,
        identity_policy='Complete actual header inventory and compiler dependency hashes; no fallback, installed-device or hardware qualification is implied.')
    files=[Path(__file__),PROBE,*sorted(SOURCE.glob('*.h'))]
    identities={str(p):sha256(p) for p in files}
    shared={str(p.relative_to(include)):dict(sha256=sha256(p),bytes=p.stat().st_size)
        for p in sorted(include.rglob('*')) if p.is_file()}
    need(bool(shared),'Selected runtime header tree is empty')
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    report=dict(schema='voxshift-realtime-reentry-report-v1',status='started',tools=package,
        source_sha256=identities,runtime_headers=runtime,complete_runtime_header_inventory=shared,
        compiler=dict(path=compiler,sha256=sha256(compiler)),builds=[],runs=[],
        policy=dict(rates=list(RATES),case_ids=list(CASE_IDS),case_count=24,
            exact_zero='Only !cycleValid && voicedWeight==0 starts from the fresh model; any positive residual or valid cycle retains the previous model.',
            injection='Existing test friend arranges labelled capture/partial-tick boundaries after actual warmup. Separate full-silence/reacquisition streams use ordinary sample ticks.',
            unchanged_routes='Neutral, Mix0 and Bypass outputs are independently compared with the raw stereo input sample by sample.',
            queue='Reported fixed delay must remain0; transformed-material acquisition is not inferred.',
            timeouts_seconds=dict(compile=30,execute=60,outer=240),core_soft_limit=0),
        scope='Actual live rolling/backend6 engine with the explicitly recorded runtime headers, at two rates and both contraction policies. Tools and runtime identities are separate. No recording/reference-host/native-wrapper/ARM/CPU-deadline/listening qualification.')
    core=resource.getrlimit(resource.RLIMIT_CORE);old_alarm=signal.getsignal(signal.SIGALRM)
    scratch=None;started=time.monotonic()
    def expired(signum,frame):raise TimeoutError('Complete rolling re-entry regression exceeded240seconds')
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]));signal.signal(signal.SIGALRM,expired);signal.alarm(240)
        version=run_case([compiler,'--version'],capture_output=True,text=True,timeout=10);version.check_returncode()
        report['compiler']['version']=version.stdout
        flags=['-std=c++17','-O2','-fno-fast-math','-pthread',*ROLLING_FLAGS,'-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
        if platform.system()=='Darwin':
            sdk=run_case(['xcrun','--show-sdk-path'],capture_output=True,text=True,timeout=10);sdk.check_returncode()
            flags+=['-isystem',str(Path(sdk.stdout.strip())/'usr/include/c++/v1')]
        with audio_workspace() as scratch:
            report['owned_workspace']=str(scratch)
            for contraction,extra in [('production',[]),('off',['-ffp-contract=off'])]:
                binary=scratch/('reentry-'+contraction);artifacts=scratch/('outputs-'+contraction);artifacts.mkdir()
                depfile=output/(contraction+'.d')
                argv=[compiler,*flags,*extra,'-I'+str(SOURCE),'-I'+str(include),'-MD','-MF',str(depfile),str(PROBE),'-o',str(binary)]
                row=dict(contraction=contraction,argv=argv);report['builds'].append(row);write_json(output/'result.json',report)
                built=run_case(argv,capture_output=True,text=True,timeout=30)
                row.update(returncode=built.returncode,stdout=built.stdout,stderr=built.stderr,
                    binary_sha256=sha256(binary) if binary.exists() else None);write_json(output/'result.json',report);built.check_returncode()
                # Enforce this probe's source and DSP Lab ownership. Tokens are
                # compiler-emitted Make dependencies, with escaped spaces.
                dependency_tokens=shlex.split(depfile.read_text().replace('\\\n',' ').partition(':')[2])
                actual=[];actual_shared={};actual_sources={}
                for token in dependency_tokens:
                    lexical=Path(token).absolute();path=lexical.resolve(strict=True)
                    record=dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)
                    actual.append(record)
                    if path.is_relative_to(include):
                        relative=str(path.relative_to(include))
                        need(relative in shared and shared[relative]=={k:record[k] for k in ('sha256','bytes')},
                            'Actual runtime dependency is outside the frozen selected inventory: '+str(path))
                        actual_shared[relative]=shared[relative]
                    elif 'dsp_lab' in lexical.parts or 'dsp_lab' in path.parts:
                        raise ValueError('DSP Lab dependency escaped the explicit runtime include: '+str(path))
                    elif path.is_relative_to(SOURCE.resolve()) or path==PROBE.resolve():
                        need(str(path) in identities and identities[str(path)]==record['sha256'],
                            'Actual engine/probe dependency changed: '+str(path))
                        actual_sources[str(path)]=record['sha256']
                    elif path.is_relative_to(ROOT):
                        raise ValueError('Unexpected project dependency outside the live engine/probe: '+str(path))
                need(bool(actual_shared) and str((SOURCE/'LowLatencyVoiceEngine.h').resolve()) in actual_sources
                    and str(PROBE.resolve()) in actual_sources,'Actual selected runtime/engine/probe dependencies missing')
                row['dependencies']=dict(depfile_sha256=sha256(depfile),actual_dependencies=actual,
                    selected_runtime_source_commit=runtime['source_commit'],actual_runtime_headers=actual_shared,
                    actual_engine_and_probe=actual_sources,no_alternate_DSP_Lab_root=True)
                write_json(output/'result.json',report)
                cmd=[str(binary),str(artifacts)];ran=run_case(cmd,capture_output=True,text=True,timeout=60)
                case=dict(contraction=contraction,argv=cmd,returncode=ran.returncode,stdout=ran.stdout,stderr=ran.stderr,
                    artifact_hashes={p.name:dict(sha256=sha256(p),bytes=p.stat().st_size) for p in sorted(artifacts.iterdir()) if p.is_file()})
                report['runs'].append(case);write_json(output/'result.json',report);ran.check_returncode()
                result=json.loads(ran.stdout);case['result']=result
                expected=[(name,rate) for rate in RATES for name in CASE_IDS]
                need(result['case_count']==24 and [(c['id'],c['rate']) for c in result['cases']]==expected,
                    'Complete declared24-case engine matrix required')
                need(result['passed'] and all(c['passed'] for c in result['cases']),'Rolling re-entry control failed')
                need(all(c['raw_route_exact'] for c in result['cases'] if c['id'] in RAW_ROUTES),'Raw-route preservation failed')
                need(all(c['latency_samples']==0 and c['finite_safe'] for c in result['cases'] if c['kind']=='actual_tick_silence_reacquisition'),
                    'Engine queue or signal/history safety changed')
                need(len(case['artifact_hashes'])==24,'Every declared case needs its complete output/model artifact')
                for c in result['cases']:
                    if 'frames' in c:
                        key=c['id']+'-'+str(c['rate'])+'.f32'
                        need(case['artifact_hashes'][key]['bytes']==c['frames']*2*4,'Complete stereo Float32 output missing')
                binary.unlink();shutil.rmtree(artifacts)
                case['owned_binary_and_outputs_removed']=not binary.exists() and not artifacts.exists();write_json(output/'result.json',report)
        need(identities=={str(p):sha256(p) for p in files},'Live source changed during focused regression')
        need(shared=={str(p.relative_to(include)):dict(sha256=sha256(p),bytes=p.stat().st_size)
            for p in sorted(include.rglob('*')) if p.is_file()},'Runtime header closure changed during regression')
        report['status']='all24_current_reentry_controls_passed_both_FP_policies'
    except BaseException as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(owned_workspace_removed=scratch is not None and not scratch.exists(),
            elapsed_wall_seconds_not_CPU_measurement=time.monotonic()-started)
        write_json(output/'result.json',report)
    need(report['owned_workspace_removed'],'DSP Lab-owned regression workspace cleanup incomplete')
    print(json.dumps(dict(status=report['status'],result=str(output/'result.json'))))

if __name__=='__main__':main()
