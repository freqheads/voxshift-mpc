"""Opt-in actual-engine70Hz/15kHz analysis-only regression, synthetic only.

Run this file with --output NEW_DIRECTORY from the immutable DSP Lab tools
environment. Merely importing it performs no work. No CPU or device claim.
Execution uses native POSIX resource limits; module import and --help do not.
"""
from pathlib import Path
import argparse,json,os,platform,shutil
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'plugins/VoxShift/src'
PROBE=ROOT/'tests/realtime_analysis_band_probe.cpp'
PIN='3160e600016fb92effabd4c3dd222598dac817c8'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    import resource  # Native POSIX execution only; keep discovery/help portable.
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    package=toolchain()
    if package.get('editable_install') or package.get('source_commit')!=PIN:
        raise ValueError('Use the immutable3160e600 DSP Lab tools environment')
    include=get_include();compiler=shutil.which(os.environ.get('CXX','c++'))
    if not compiler:raise ValueError('C++17 compiler not found')
    files=[Path(__file__),PROBE,*sorted(SOURCE.glob('*.h'))]
    identities={str(path):sha256(path) for path in files}
    report=dict(schema='voxshift-actual-analysis-band-report-v1',status='started',dsp_lab=package,
        source_sha256=identities,include=str(include),builds=[],runs=[],
        scope='Actual common rolling engine, mono/stable-energy stereo filters and raw histories at five rates. Synthetic inputs only; no audio files, CPU timing, callback/miss/hardware/listening/default qualification.')
    core=resource.getrlimit(resource.RLIMIT_CORE);scratch=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as scratch:
            report['owned_workspace']=str(scratch)
            flags=['-std=c++17','-O2','-fno-fast-math','-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                '-DVOXSHIFT_RUNTIME_PROFILE=3','-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6',
                '-DVOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1',
                '-DVOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1','-DVOXSHIFT_RESEARCH_CACHED_READ_SESSION=1',
                '-DVOXSHIFT_STUDIO_RENDERER=0','-DVOXSHIFT_GUIDED_STEREO_RENDERER=0',
                '-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1']
            if platform.system()=='Darwin':
                sdk=run_case(['xcrun','--show-sdk-path'],capture_output=True,text=True,timeout=10)
                sdk.check_returncode();flags+=['-isystem',str(Path(sdk.stdout.strip())/'usr/include/c++/v1')]
            for contraction,extra in (('default',[]),('off',['-ffp-contract=off'])):
                binary=scratch/('analysis-band-'+contraction)
                argv=[compiler,*flags,*extra,'-I'+str(SOURCE),'-I'+str(include),str(PROBE),'-o',str(binary)]
                build=run_case(argv,capture_output=True,text=True,timeout=60)
                report['builds'].append(dict(contraction=contraction,argv=argv,returncode=build.returncode,stdout=build.stdout,stderr=build.stderr,
                    binary_sha256=sha256(binary) if binary.exists() else None));write_json(output/'result.json',report)
                build.check_returncode()
                run=run_case([str(binary)],capture_output=True,text=True,timeout=60)
                row=dict(contraction=contraction,returncode=run.returncode,stdout=run.stdout,stderr=run.stderr)
                report['runs'].append(row);write_json(output/'result.json',report)
                run.check_returncode();row['result']=json.loads(run.stdout)
                if not row['result']['passed']:raise ValueError('Actual engine analysis-band regression failed')
            report['sources_unchanged']=identities=={str(path):sha256(path) for path in files}
            if not report['sources_unchanged']:raise ValueError('Live source changed during focused check')
            report['status']='passed'
    except BaseException as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report['owned_workspace_removed']=scratch is not None and not scratch.exists()
        write_json(output/'result.json',report)


if __name__=='__main__':main()
