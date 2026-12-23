"""Plan/run serial actual-native timing for frozen VoxShift guard variants.

SDK cpu20_probe owns hosting and DSP Lab owns clocks, paired order/statistics,
provenance and scratch lifetime. This adapter owns variant/workload acceptance.
No command builds or installs a plugin. Plan never executes a timing probe.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess

import numpy as np
from dsp_lab.benchmark import paired_order, summarize_pairs, validate_sample
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace
from cpu20 import ROOT, fixed_state_comparison

SCHEMA='voxshift-pitch-guard-cpu-plan-v1'


def comparable_states(reference,candidate):
    """Compare workload/control/timing; expose intentional signal differences.

    Filter variants may change correction decisions and therefore audio. This
    is a timing-comparability gate, never an audio-preservation/quality gate.
    Every terminal value/equality diagnostic remains in the returned mapping.
    """
    checks=fixed_state_comparison(reference,candidate)
    comparable=all(checks[key] for key in ('audio_controls_equal','workload_equal','reported_latency_fixed'))
    comparable=comparable and all(checks['fixed_policy_evidence'].values())
    return {'comparable':comparable,'state_diagnostics':checks,
            'signal_equality_required':False,'quality_claim':False}


def load_build(path,profile,band):
    path=path.resolve();record=json.loads(path.read_text())
    if (record.get('schema')!='voxshift-pitch-guard-native-build-v1' or
            record.get('profile')!=profile or record.get('voice_band') is not band):
        raise ValueError('Unexpected frozen guard variant: '+str(path))
    expected={f'VOXSHIFT_PITCH_GUARD_PROFILE={profile}',f'VOXSHIFT_PITCH_GUARD_VOICE_BAND={int(band)}'}
    if set(record.get('definitions',()))!=expected:raise ValueError('Variant definitions differ')
    if sha256(record['library'])!=record['library_sha256']:raise ValueError('Library changed since build')
    sources={str(path.parent/'project/src'/name):digest for name,digest in record['source_sha256'].items()}
    if any(sha256(name)!=digest for name,digest in sources.items()):raise ValueError('Frozen source changed')
    return {'build_manifest':str(path),'build_manifest_sha256':sha256(path),'record':record,'frozen_sources':sources}


def normalized_command(build):
    record=build['record'];directory=str(Path(record['library']).parent)
    argv=record['commands'][0]['argv']
    return [('<profile>' if value.startswith('-DVOXSHIFT_PITCH_GUARD_PROFILE=') else
             '<voice-band>' if value.startswith('-DVOXSHIFT_PITCH_GUARD_VOICE_BAND=') else
             value.replace(directory,'<variant>')) for value in argv]


def make_plan(args):
    builds={'p0':load_build(args.baseline_build,0,True),
            'p2-band1':load_build(args.filtered_build,2,True),
            'p2-band0':load_build(args.voice_band_off_build,2,False)}
    reference=builds['p2-band1']['record']
    for build in builds.values():
        if build['record']['source_sha256']!=reference['source_sha256']:raise ValueError('Variant source snapshots differ')
        if build['record']['dsp_lab']!=reference['dsp_lab']:raise ValueError('Variant shared pins differ')
        if normalized_command(build)!=normalized_command(builds['p2-band1']):raise ValueError('Compiler recipes differ beyond declared defines/paths')
    if toolchain().get('source_commit')!=reference['dsp_lab'].get('source_commit'):raise ValueError('Active shared pin differs from variant build')
    probe=json.loads(args.runner_build.read_text())
    if sha256(probe['binaries']['native'])!=probe['sha256']['native']:raise ValueError('Timing probe changed')
    if probe['source_sha256']!=sha256(ROOT/'comparison/cpu20_probe.cpp'):raise ValueError('Probe source differs')
    if probe['sdk_host_sha256']!=sha256(ROOT/'scripts/host-sim/host_sim.cpp'):raise ValueError('Probe SDK source differs')
    guard=Path(builds['p2-band1']['build_manifest']).parent/'project/src/PitchCorrectionGuard.h'
    source=guard.read_text()
    if 'Unlike optional voice shaping, this stage cannot be switched off.' not in source or 'delivered=antiAlias_.process' not in source:
        raise ValueError('Review mandatory anti-alias topology before benchmarking')
    artifacts={str(args.runner_build.resolve()):sha256(args.runner_build),str(Path(probe['binaries']['native']).resolve()):probe['sha256']['native'],str(Path(__file__).resolve()):sha256(__file__)}
    for path in (ROOT/'comparison/cpu20_probe.cpp',ROOT/'scripts/host-sim/host_sim.cpp',get_include()/'dsp_lab/benchmark.hpp',*sorted((ROOT/'framework').glob('*.h'))):
        artifacts[str(path)]=sha256(path)
    for build in builds.values():
        artifacts.update(build['frozen_sources']);artifacts[build['build_manifest']]=build['build_manifest_sha256'];artifacts[build['record']['library']]=build['record']['library_sha256']
    plan={'schema':SCHEMA,'builds':builds,'runner':probe,'artifacts_sha256':artifacts,'dsp_lab':toolchain(),
        'workload':{'rate':48000,'block':128,'warmup':256,'iterations':1500,'pairs':6,'inputs':['tone','noise'],'cases':['neutral','quantize','robot'],'policy':'Existing cpu20_probe physical controls unchanged; source is two seconds rounded down to whole callbacks and repeated without reset.'},
        'input_recipes':{'tone':'SDK0.3peak220Hzsine, identical stereo.','noise':'SDKseed777 pink-ish noise bursts: half-beat on,1.5beats off,120BPM; identical stereo.'},
        'comparisons':{'optional_voice_band_off':{'reference':'p2-band1','candidate':'p2-band0'},'profile2_overhead':{'reference':'p0','candidate':'p2-band1'}},
        'anti_alias_policy':'Both profile2 variants retain identical mandatory FIR decimator source; only optional80HzHP/10kLP biquads are disabled inband0. Profile0 retains its existing tracker design.',
        'preflight':'Each variant/input/mode renders complete untimed output at the identical warmup/iteration counts; verify finite complete output and retain digest/bytes. Each timed execution must reproduce its OWN preflight terminal state/audio exactly.',
        'timing_policy':'Serial balancedAB/BA pairs via DSP Lab; input generation/read, allocation, host setup, warmup and terminal validation excluded from timing. Callback loop/fences/timers remain included. Retain all pairs, no filtering/fitting/retries.',
        'scope':'Actual native whole-plugin batches on this Mac. Intentional analysis choices can alter branch/correction behavior; this is not isolated biquad cost, sonic equivalence, full-rate deadline, MPC CPU or hardware latency evidence.'}
    if args.output.exists():raise FileExistsError(args.output)
    write_json(args.output,plan);print(args.output)


def verify_artifacts(plan):
    for path,digest in plan['artifacts_sha256'].items():
        if sha256(path)!=digest:raise ValueError('Frozen artifact changed: '+path)


def measure(args):
    plan=json.loads(args.plan.read_text())
    if plan.get('schema')!=SCHEMA:raise ValueError('Unsupported CPU plan')
    verify_artifacts(plan)
    args.output.mkdir(parents=True,exist_ok=False)
    work=plan['workload'];probe=plan['runner']['binaries']['native']
    report={'schema':'voxshift-pitch-guard-cpu-result-v1','status':'running','plan':plan,'plan_sha256':sha256(args.plan),
            'platform':platform.platform(),'machine':platform.machine(),'logical_cores':os.cpu_count(),'load_average_before':list(os.getloadavg()),'preflight':{},'comparisons':{}}
    def save():write_json(args.output/'summary.json',report)
    def run(variant,case,input_name,tag,dump=None):
        argv=[probe,plan['builds'][variant]['record']['library'],case,str(work['rate']),str(work['block']),str(work['warmup']),str(work['iterations']),input_name]
        if dump is not None:argv.append(str(dump))
        result=subprocess.run(argv,capture_output=True,text=True,timeout=120)
        write_json(args.output/(tag+'-execution.json'),{'argv':argv,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        result.check_returncode();return json.loads(result.stdout)
    save()
    try:
        with audio_workspace() as scratch:
            for input_name in work['inputs']:
                for case in work['cases']:
                    key=input_name+'-'+case;report['preflight'][key]={}
                    for variant in plan['builds']:
                        path=Path(scratch)/(variant+'.f32')
                        sample=run(variant,case,input_name,key+'-'+variant+'-preflight',path)
                        values=np.fromfile(path,dtype=np.float32)
                        expected=(work['warmup']+work['iterations'])*work['block']*2
                        if len(values)!=expected or not np.isfinite(values).all():raise ValueError('Invalid complete preflight output')
                        if sample.get('timed') is not False or sample.get('wall_seconds')!=0 or sample.get('cpu_seconds')!=0:raise ValueError('Preflight must be untimed')
                        report['preflight'][key][variant]={'sha256':sha256(path),'bytes':path.stat().st_size,'readback':sample};path.unlink()
                    save()
            for comparison,labels in plan['comparisons'].items():
                report['comparisons'][comparison]={}
                for input_name in work['inputs']:
                    for case in work['cases']:
                        key=input_name+'-'+case;pairs=[]
                        for index,order in enumerate(paired_order(work['pairs'])):
                            row={'order':list(order)}
                            for label in order:
                                variant=labels[label]
                                sample=run(variant,case,input_name,f'{comparison}-{key}-{index}-{label}')
                                validate_sample(sample)
                                if sample.get('timed') is not True:raise ValueError('Expected measured callback batch')
                                same=fixed_state_comparison(report['preflight'][key][variant]['readback'],sample)
                                if not same['equal']:raise ValueError('Timed run changed its own preflight terminal state/audio')
                                row[label]=sample
                            row['comparison']=comparable_states(row['reference'],row['candidate'])
                            if not row['comparison']['comparable']:raise ValueError('Timed controls/workload/fixed timing differ')
                            pairs.append(row)
                            report['comparisons'][comparison][key]=summarize_pairs(pairs);save()
                        print(comparison,key,'paired CPU reduction%',report['comparisons'][comparison][key]['statistics']['cpu']['reduction_percent']['median'],flush=True)
        verify_artifacts(plan);report.update(status='completed_measurement',frozen_artifacts_unchanged=True,load_average_after=list(os.getloadavg()))
    except Exception as error:
        report.update(status='failed',error=str(error));save();raise
    save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    plan=sub.add_parser('plan');plan.add_argument('--baseline-build',type=Path,required=True);plan.add_argument('--filtered-build',type=Path,required=True);plan.add_argument('--voice-band-off-build',type=Path,required=True);plan.add_argument('--runner-build',type=Path,required=True);plan.add_argument('--output',type=Path,required=True);plan.set_defaults(function=make_plan)
    run=sub.add_parser('measure');run.add_argument('--plan',type=Path,required=True);run.add_argument('--output',type=Path,required=True);run.set_defaults(function=measure)
    args=parser.parse_args();args.function(args)

if __name__=='__main__':main()
