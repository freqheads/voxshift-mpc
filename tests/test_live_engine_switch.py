"""Live engine ABI controls and an explicit compiled native-routing check.

Normal discovery runs only authored ABI controls. ``--execute --output NEW``
runs the actual current native probe, with DSP Lab owning build/run scratch.
No recording, installed reference, MPC access or CPU benchmark is involved.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import platform
import resource
import shutil
import sys
import time
import unittest

from dsp_lab.cpp import get_include, compare_git_revision
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT/'tests/live_engine_switch_probe.cpp'
REFERENCE = 'd1dd37ba9aded9ebf94f68e4d85a0dba3d7a391c'
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
spec = importlib.util.spec_from_file_location('live_switch_candidate_host', ROOT/'comparison/candidate_host.py')
adapter = importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)


class VersionedLatencyABI(unittest.TestCase):
    def fixture(self, version=2, policy=0, latency=2048, engine=0, live=None):
        state = {'version': version, 'policy': policy, 'latency': latency, 'engine': engine,
                 'live': float(policy) if live is None else live, 'writes': []}
        def dispatch(opcode, *, index, value, opt=0.):
            self.assertEqual(opcode, 50);self.assertEqual(index, adapter.LATENCY_VENDOR_INDEX)
            if value == 0:return state['version']
            if value == 1:return state['policy']
            if value == 2:
                state['writes'].append(opt);state['policy']=int(opt);state['live']=float(opt)
                state['latency']=0 if opt else 2048;state['engine']=int(opt);return 1
            if value == 3:return state['latency']
            if value == 4:return 1
            if value == 5:
                self.assertEqual(version,2,'API1 must not be queried for new active-engine slot')
                return state['engine']
            self.fail('Unexpected own-plugin query')
        return state,dispatch

    def test_v2_selection_records_the_real_engine_contract(self):
        state,dispatch=self.fixture()
        actual=adapter.select_latency_policy(dispatch,'adaptive')
        self.assertEqual(state['writes'],[1.])
        self.assertEqual(actual['api_version'],2)
        self.assertEqual(actual['effective'],'adaptive')
        self.assertEqual(actual['engine_policy'],'fixed_studio_or_adaptive_rolling')
        self.assertEqual(actual['active_engine_at_selection'],'rolling')
        self.assertEqual(actual['applied_latency_samples_at_selection'],0)

    def test_v2_observation_reads_without_setting(self):
        state,dispatch=self.fixture(policy=1,latency=0,engine=1)
        actual=adapter.latency_observation(dispatch,lambda index: state['live'],14,0)
        self.assertEqual(actual['active_engine_index'],1)
        self.assertEqual(actual['live_normalized'],1.)
        self.assertEqual(actual['applied_latency_samples'],0)
        self.assertEqual(state['writes'],[])

    def test_v1_retains_historical_neutral_only_meaning(self):
        state,dispatch=self.fixture(version=1,policy=1,latency=2048)
        actual=adapter.select_latency_policy(dispatch,'native')
        observed=adapter.latency_observation(dispatch,lambda index:1.,14,2048)
        self.assertEqual(actual['api_version'],1)
        self.assertEqual(observed['applied_latency_samples'],2048)
        self.assertNotIn('engine_policy',actual)
        self.assertNotIn('active_engine',observed)
        self.assertEqual(state['writes'],[])

    def test_invalid_v2_engine_cannot_certify_a_capture(self):
        _,dispatch=self.fixture(engine=2)
        with self.assertRaisesRegex(ValueError,'active-engine'):
            adapter.latency_observation(dispatch,lambda index:0.,14,2048)
        with self.assertRaisesRegex(ValueError,'active-engine'):
            adapter.select_latency_policy(dispatch,'native')

    def test_future_api_is_rejected(self):
        _,dispatch=self.fixture(version=3)
        with self.assertRaisesRegex(ValueError,'version'):
            adapter.select_latency_policy(dispatch,'fixed')

    def test_selectorless_research_library_stays_as_built(self):
        _,dispatch=self.fixture(version=0)
        actual=adapter.select_latency_policy(dispatch,'fixed')
        self.assertEqual(actual['effective'],'legacy_as_built')
        with self.assertRaisesRegex(ValueError,'unavailable'):
            adapter.select_latency_policy(dispatch,'adaptive')


def execute(output, preservation=True, *, routing=True, in_place=False, extra_contracts=False):
    """Actual native-wrapper/core checks; no test doubles in the C++ probe."""
    if output.exists():raise ValueError('Fresh output directory required')
    if toolchain()['source_commit'] != PIN:raise ValueError('Use the published safe-setup tools pin')
    output.mkdir(parents=True)
    include=get_include().resolve();compiler=shutil.which(os.environ.get('CXX','c++'))
    if compiler is None:raise ValueError('C++17 compiler unavailable')
    report=dict(schema='voxshift-live-engine-native-validation-v1',status='started',
        tools=toolchain(),source=sha256(PROBE),runner=sha256(__file__),
        source_headers=bundle_hashes(ROOT/'plugins/VoxShift/src'),
        runtime_headers=bundle_hashes(include),compiler=dict(path=compiler,sha256=sha256(compiler)),
        rates=[44100,48000],channels=[1,2],block_partition=[1,37,128,511],
        static_control_cases=12,actual_cases_per_FP=(3 if extra_contracts else 2 if in_place else 96) if routing else 0,
        requested_native_routing=routing,requested_in_place=in_place,
        requested_extra_contracts=extra_contracts,
        FP=['production','off'],builds=[],runs=[],
        frozen_studio_reference=REFERENCE,studio_preservation=[],
        waveform_fitting=False,CPU_timing=False,device=False,private_audio=False,
        scope='Current native wrapper route/oracle/state/allocation checks; not new tracking accuracy, listening or deadline acceptance')
    save=lambda:write_json(output/'result.json',report)
    flags=['-std=c++17','-O2','-fno-fast-math','-pthread']
    if platform.system()=='Darwin':
        selected=run_case(['xcrun','--sdk','macosx','--show-sdk-path'],capture_output=True,text=True,timeout=10)
        selected.check_returncode();flags+=['-isystem',str(Path(selected.stdout.strip())/'usr/include/c++/v1')]
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;started=time.monotonic();save()
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        version=run_case([compiler,'--version'],capture_output=True,text=True,timeout=10);version.check_returncode()
        report['compiler']['version']=version.stdout;save()
        with audio_workspace() as work:
            report['owned_workspace']=str(work)
            for fp,extra in [('production',[]),('off',['-ffp-contract=off'])]:
                if routing:
                    binary=work/('native-'+fp)
                    command=[compiler,*flags,*extra,'-I'+str(ROOT/'plugins/VoxShift/src'),'-I'+str(ROOT/'framework'),'-I'+str(include),str(PROBE),'-o',str(binary)]
                    row=dict(FP=fp,command=command);report['builds'].append(row);save()
                    built=run_case(command,capture_output=True,text=True,timeout=120)
                    row.update(returncode=built.returncode,stdout=built.stdout,stderr=built.stderr);save();built.check_returncode()
                    row['binary_sha256']=sha256(binary)
                    mode=['--extra-contracts'] if extra_contracts else ['--in-place'] if in_place else []
                    child=run_case([str(binary),*mode],capture_output=True,text=True,timeout=120)
                    run=dict(FP=fp,returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);report['runs'].append(run);save();child.check_returncode()
                    observed=json.loads(child.stdout)
                    if not observed['passed'] or observed['cases']!=(3 if extra_contracts else 2 if in_place else 96):raise ValueError('Incomplete Live route probe')
                    run['observation']=observed;save()
                if preservation:
                    compared=compare_git_revision(PROBE,ROOT,REFERENCE,
                        source_paths=['plugins/VoxShift/src','framework'],
                        include_subdirs=['plugins/VoxShift/src','framework'],extra_includes=[include],
                        compiler=compiler,flags=[*flags,*extra,'-DVOXSHIFT_SWITCH_STUDIO_ONLY=1'],timeout=120)
                    report['studio_preservation'].append(dict(FP=fp,report=compared));save()
                    if not compared['equal']:raise ValueError('Live-off differs from frozen Studio output')
            report['status']='passed_current_native_live_routes';report['passed']=True
    except BaseException as error:
        report.update(status='failed_or_incomplete',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists())
        save()
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true');parser.add_argument('--output',type=Path)
    parser.add_argument('--no-preservation',action='store_true',help='Declare root-owned separate preservation instead')
    parser.add_argument('--preservation-only',action='store_true',help='Run the frozen Studio wrapper comparison without repeating current routing cases')
    parser.add_argument('--in-place-only',action='store_true',help='Run only the two declared in-place handoff cases')
    parser.add_argument('--extra-contracts-only',action='store_true',help='Run the two in-place handoffs plus the separate256KiB native-SDK stack case')
    args,remaining=parser.parse_known_args()
    if args.execute:
        if args.output is None:parser.error('--output NEW is required')
        if args.preservation_only and (args.no_preservation or args.in_place_only or args.extra_contracts_only):
            parser.error('--preservation-only cannot be combined with the other mode selectors')
        if args.in_place_only and args.extra_contracts_only:parser.error('Select one focused native mode')
        execute(args.output.resolve(),not args.no_preservation,routing=not args.preservation_only,
                in_place=args.in_place_only,extra_contracts=args.extra_contracts_only)
    else:unittest.main(argv=[sys.argv[0],*remaining])
