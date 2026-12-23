"""VoxShift-specific build and paired CPU campaign adapter.

SDK Builder/host own compilation and native loading; DSP Lab owns timing,
statistics, hashes and report writes. This adapter declares source variants,
callbacks, controls and the acceptance cohort. Never use it to install a plugin.
"""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from types import SimpleNamespace

from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'measurements/cpu20'
os.environ.setdefault('ZIG_GLOBAL_CACHE_DIR',str(WORK/'zig-global'))
os.environ.setdefault('ZIG_LOCAL_CACHE_DIR',str(WORK/'zig-local'))
BASELINE='a91ca84f73a22747ee849946343e2537c8bb863f'
CASES=('neutral','pitch','formant-down','formant-up','quantize','robot','drive','dry','bypass')


def sdk_module():
    sys.path.insert(0,str(ROOT/'scripts'))
    spec=importlib.util.spec_from_file_location('voxshift_cpu20_sdk',ROOT/'scripts/build.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def build(args):
    folder=WORK/'builds'/args.name
    folder.mkdir(parents=True,exist_ok=False)
    project=folder/'project';(project/'src').mkdir(parents=True)
    (project/'plugin.json').write_bytes(subprocess.check_output(['git','-C',str(ROOT),'show',BASELINE+':plugins/VoxShift/plugin.json']))
    for filename in ('VoxShift.cpp','VoiceEngine.h'):
        (project/'src'/filename).write_bytes(subprocess.check_output(['git','-C',str(ROOT),'show',BASELINE+':plugins/VoxShift/src/'+filename]))
    if args.engine:shutil.copyfile(args.engine,project/'src/VoiceEngine.h')
    if args.wrapper:shutil.copyfile(args.wrapper,project/'src/VoxShift.cpp')
    sdk=sdk_module()
    namespace=SimpleNamespace(toolchain='zig' if args.arm64 else 'gcc',zig=args.zig,
        native_toolchain='system',debug=False,define=[],mac_sign='auto',win_sign='auto')
    builder=sdk.Builder(namespace,str(project),json.loads((project/'plugin.json').read_text()))
    original_flags=builder.common_flags
    # Explicit experiment include precedence; the maintained product continues
    # to resolve only its pinned DSP Lab headers. No SDK file is modified.
    overrides=([args.fft_include] if args.fft_include else [])+args.include_dir
    builder.common_flags=lambda: ['-I'+str(path.resolve()) for path in overrides]+original_flags()
    commands=[];original_compile=builder.compile
    def recorded_compile(label,argv,output,*extra,**kwargs):
        commands.append({'label':label,'argv':list(map(str,argv))})
        return original_compile(label,argv,output,*extra,**kwargs)
    builder.compile=recorded_compile
    suffix='.dylib' if platform.system()=='Darwin' else '.so'
    native=folder/('voxshift'+suffix);assert builder.build_native(str(native))
    libraries={'native':str(native)}
    if args.arm64:
        arm=folder/'voxshift-arm64.so';builder.build_arm('arm64',str(arm));libraries['arm64']=str(arm)
    record={'schema':'voxshift-cpu20-build-v1','name':args.name,'reference_commit':BASELINE,
        'libraries':libraries,'library_sha256':{key:sha256(value) for key,value in libraries.items()},
        'source_sha256':{p.name:sha256(p) for p in sorted((project/'src').iterdir())},
        'override_headers_sha256':{str(p.resolve()):sha256(p) for directory in overrides for p in sorted(directory.rglob('*.hpp'))},
        'fft_include':str(args.fft_include.resolve()) if args.fft_include else None,
        'fft_header_sha256':sha256(args.fft_include/'dsp_lab/runtime_fft.hpp') if args.fft_include else sha256(get_include()/'dsp_lab/runtime_fft.hpp'),
        'dsp_lab':toolchain(),'commands':commands}
    write_json(folder/'build.json',record);print(folder/'build.json')


def runner(args):
    folder=WORK/'runner';folder.mkdir(parents=True,exist_ok=True)
    sdk=sdk_module();source=ROOT/'comparison/cpu20_probe.cpp';commands=[]
    native=folder/'cpu20-probe-native'
    command=sdk.find_system_cxx()+['-std=c++17','-O2','-I'+str(get_include()),str(source),'-o',str(native)]
    subprocess.run(command,check=True);commands.append(command)
    binaries={'native':str(native)}
    if args.arm64:
        arm=folder/'cpu20-probe-arm64';zig=sdk.find_zig(args.zig)
        command=zig+['c++','-std=c++17','-O2','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55',
            '-I'+str(get_include()),str(source),'-o',str(arm)]
        subprocess.run(command,check=True);commands.append(command);binaries['arm64']=str(arm)
    write_json(folder/'build.json',{'binaries':binaries,'sha256':{key:sha256(path) for key,path in binaries.items()},
        'source_sha256':sha256(source),'sdk_host_sha256':sha256(ROOT/'scripts/host-sim/host_sim.cpp'),
        'benchmark_header_sha256':sha256(get_include()/'dsp_lab/benchmark.hpp'),'commands':commands})
    print(folder/'build.json')


def verified_build(path):
    record=json.loads(path.read_text())
    for target,library in record['libraries'].items():
        if sha256(library)!=record['library_sha256'][target]:raise ValueError('Library changed since build: '+target)
    return record


def verified_runner():
    record=json.loads((WORK/'runner/build.json').read_text())
    for target,binary in record['binaries'].items():
        if sha256(binary)!=record['sha256'][target]:raise ValueError('Runner changed since build: '+target)
    return record


def measure(args):
    destination=args.out.resolve();destination.mkdir(parents=True,exist_ok=False)
    records={key:verified_build(path) for key,path in [('reference',args.reference),('candidate',args.candidate)]}
    probe=verified_runner()
    command=probe['binaries']['native']
    reports={}
    for case in args.cases.split(','):
        if case not in CASES:raise ValueError('Unknown case: '+case)
        pairs=[]
        for index,order in enumerate(paired_order(args.pairs)):
            row={'order':list(order)}
            for label in order:
                library=records[label]['libraries']['native']
                argv=[command,library,case,str(args.rate),str(args.block),str(args.warmup),str(args.iterations),args.input]
                result=subprocess.run(argv,check=True,capture_output=True,text=True,timeout=120)
                row[label]=json.loads(result.stdout)
                write_json(destination/(case+'-pair'+str(index)+'-'+label+'.json'),row[label])
            row['comparison']=fixed_state_comparison(row['reference'],row['candidate'])
            if not row['comparison']['equal']:raise ValueError('Benchmark controls, terminal audio or fixed-latency contract differs')
            pairs.append(row)
        reports[case]=summarize_pairs(pairs)
        write_json(destination/'summary.json',{'schema':'voxshift-cpu20-timing-v1','platform':platform.platform(),
            'machine':platform.machine(),'runner':probe,'builds':records,'input':args.input,
            'rate':args.rate,'block':args.block,'cases':reports,'scope':'Actual native VST2 callback batches; no deadline or MPC CPU claim.'})
        print(case,'CPU reduction percent',reports[case]['statistics']['cpu']['reduction_percent']['median'],flush=True)


def fixed_state_comparison(reference, candidate):
    """Compare two raw probe readbacks under the fixed-study state contract.

    Applies to timed and untimed probes; does not establish full output parity.
    Eight actual normalized controls and terminal audio must match exactly.
    Modern libraries must confirm FixedStudio and 2048 applied samples;
    selector-less legacy libraries retain their explicit as-built provenance
    and 2048 reported samples. Callback counts and selection provenance stay
    in the raw records without becoming signal-preservation requirements.
    Missing snapshots raise ValueError instead of silently using old reports.
    """
    policies = {}
    for label, readback in (('reference', reference), ('candidate', candidate)):
        if not isinstance(readback, dict):
            raise ValueError('Missing probe readback: '+label)
        parameters = readback.get('audio_parameters_normalized')
        if (not isinstance(parameters, list) or len(parameters) != 8 or
                any(type(value) not in (int, float) or not math.isfinite(value) or
                    not 0 <= value <= 1 for value in parameters)):
            raise ValueError('Expected eight actual normalized audio controls: '+label)
        for key in ('last_block_energy', 'last_block_peak'):
            value = readback.get(key)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError('Expected finite terminal audio summary: '+label)
        if any(key not in readback for key in
               ('latency_policy_api', 'latency_policy_readback', 'applied_latency_samples')):
            raise ValueError('Rebuild the CPU probe for explicit policy observations: '+label)
        api = readback.get('latency_policy_api')
        if type(api) is int and api == 1:
            policies[label] = (readback.get('latency_policy') == 'fixed' and
                               readback.get('latency_policy_readback') == 0 and
                               readback.get('applied_latency_samples') == 2048)
        elif type(api) is int and api == 0:
            policies[label] = (readback.get('latency_policy') == 'legacy_as_built' and
                               readback.get('latency_policy_readback') is None and
                               readback.get('applied_latency_samples') is None)
        else:
            policies[label] = False
    left, right = reference, candidate
    context = ('schema', 'case', 'sample_rate', 'block_size', 'iterations', 'warmup_iterations')
    checks = {
        'audio_controls_equal': left['audio_parameters_normalized'] == right['audio_parameters_normalized'],
        'workload_equal': all(key in left and key in right and left[key] == right[key] for key in context),
        'reported_latency_fixed': left.get('latency_samples') == right.get('latency_samples') == 2048,
        'fixed_policy_evidence': policies,
        'terminal_audio_equal': all(key in left and key in right and left[key] == right[key]
                                    for key in ('last_block_energy', 'last_block_peak')),
    }
    checks['equal'] = all(value if not isinstance(value, dict) else all(value.values())
                          for value in checks.values())
    return checks


def quality_comparison(reference, candidate):
    """Add exact full-output and untimed requirements to the fixed-state gate.

    Each input contains ``sha256``, positive ``bytes`` and raw ``readback``.
    The raw readbacks and callback/provenance counters are never modified.
    """
    for label, output in (('reference', reference), ('candidate', candidate)):
        if not isinstance(output.get('sha256'), str) or len(output['sha256']) != 64:
            raise ValueError('Missing output digest: '+label)
        if type(output.get('bytes')) is not int or output['bytes'] <= 0:
            raise ValueError('Missing output byte count: '+label)
    left, right = reference.get('readback'), candidate.get('readback')
    checks = fixed_state_comparison(left, right)
    checks.update(
        audio_bytes_equal=all(reference[key] == candidate[key] for key in ('sha256', 'bytes')),
        untimed=all(row.get('timed') is False and row.get('wall_seconds') == 0 and
                    row.get('cpu_seconds') == 0 for row in (left, right)))
    checks['equal'] = checks['equal'] and checks['audio_bytes_equal'] and checks['untimed']
    return checks


def quality(args):
    reference=verified_build(args.reference);candidate=verified_build(args.candidate)
    runner=verified_runner();probe=runner['binaries']['native'];checks=[]
    report={'schema':'voxshift-cpu20-native-quality-v1','status':'running','exact':False,
        'builds':{'reference':reference,'candidate':candidate},'runner':runner,'checks':checks,
        'scope':'Exact unfitted complete float32 outputs, actual eight-control state, terminal audio summaries and fixed policy/latency; static cases only. Raw callback counts and policy-selection provenance are retained separately. Automation/reset source oracle is separate.'}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    if args.out.exists():raise FileExistsError(args.out)
    write_json(args.out,report)
    with audio_workspace() as temporary:
        try:
            for rate in (8000,44100,48000,96000,192000):
                for block in (1,37,128,511):
                    for case in CASES:
                        for stale in temporary.glob('*.f32'):stale.unlink()
                        outputs=[]
                        current={'rate':rate,'block':block,'case':case,'outputs':outputs}
                        report['current']=current
                        for label,build_record in [('reference',reference),('candidate',candidate)]:
                            output=temporary/(label+'.f32')
                            warmup=(4096+block-1)//block
                            iterations=(16384+block-1)//block
                            argv=[probe,build_record['libraries']['native'],case,str(rate),str(block),str(warmup),str(iterations),'pad',str(output)]
                            result=subprocess.run(argv,capture_output=True,text=True,timeout=120)
                            current[label+'_execution']={'argv':argv,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr}
                            result.check_returncode()
                            outputs.append({'sha256':sha256(output),'bytes':output.stat().st_size,'readback':json.loads(result.stdout)})
                        comparison=quality_comparison(outputs[0],outputs[1])
                        checks.append({'rate':rate,'block':block,'case':case,
                                       'equal':comparison['equal'],'comparison':comparison,'outputs':outputs})
                        if not comparison['equal']:raise ValueError('Native output, controls or fixed-latency contract differs')
            report.pop('current',None)
            report.update(status='passed',exact=True)
        except Exception as error:
            failed=args.out.parent/(args.out.stem+'-failure')
            failed.mkdir(parents=True,exist_ok=False)
            for output in temporary.glob('*.f32'):shutil.copyfile(output,failed/output.name)
            report.update(status='failed',error=str(error),failure_audio=str(failed))
            if isinstance(error,subprocess.TimeoutExpired):
                report['timeout']={'command':error.cmd,'timeout':error.timeout,
                    'stdout':str(error.stdout),'stderr':str(error.stderr)}
            write_json(args.out,report)
            raise
    write_json(args.out,report)
    print('Native exact comparisons passed:',len(checks))


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('build');p.add_argument('--name',required=True);p.add_argument('--engine',type=Path);p.add_argument('--wrapper',type=Path);p.add_argument('--fft-include',type=Path);p.add_argument('--include-dir',type=Path,action='append',default=[]);p.add_argument('--arm64',action='store_true');p.add_argument('--zig');p.set_defaults(function=build)
    p=sub.add_parser('runner');p.add_argument('--arm64',action='store_true');p.add_argument('--zig');p.set_defaults(function=runner)
    for name,function in [('measure',measure),('quality',quality)]:
        p=sub.add_parser(name);p.add_argument('--reference',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.set_defaults(function=function)
        if name=='measure':
            p.add_argument('--pairs',type=int,default=5);p.add_argument('--rate',type=int,default=48000);p.add_argument('--block',type=int,default=128);p.add_argument('--warmup',type=int,default=256);p.add_argument('--iterations',type=int,default=1500);p.add_argument('--input',default='pad');p.add_argument('--cases',default=','.join(CASES))
    args=parser.parse_args();args.function(args)


if __name__=='__main__':main()
