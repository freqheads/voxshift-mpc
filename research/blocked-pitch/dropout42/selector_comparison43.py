"""Bounded matched synthetic selector study, no plugin/audio/device execution."""
from pathlib import Path
import importlib.util
import json
import resource
import shutil
import signal
import subprocess
import sys
import time

from dsp_lab import cpp
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUTPUT=ROOT/'evidence/blocked-pitch/dropout42/selector-synthetic02'
BRIDGE=ROOT/'research/blocked-pitch/worker41/heap_bridge41.py'
BRIDGE_HASH='f810338d5f09b8a0b3133e300c33b11f7d645ffbce8ad414ae9aa091acf1fd06'
PIN='58b0d3df78611089b80d910fad3a3295360c69d2'
CXX=Path('/private/tmp/dsp-lab-magnitude25-tools/c++')
CXX_HASH='574f93aa61978c73f9c66819cf2fe47c38c776068091edcc34271a49ae7aed88'
HEADERS=Path('/private/tmp/voxshift-worker41-heap-git-env/lib/python3.13/site-packages/dsp_lab/include')
ORIGINAL=HERE/'confidence-hysteresis03/original/src'
FIXTURE=ROOT/'tests/adaptive_voice_tracker_probe.cpp'
PROBE=HERE/'selector_comparison43.cpp'
ARM_PLAN=ROOT/'evidence/blocked-pitch/worker41/loading-arm02/plan.json'


def require(value,message):
    if not value:raise ValueError(message)


def deadline(signum,frame):
    raise TimeoutError('Declared180second complete phase bound exceeded')


def main():
    require(sys.flags.isolated and sys.dont_write_bytecode,'Use isolated -I -B tools')
    require(toolchain()['source_commit']=='a78841f89c93baeea496ae19b5ce8a5354c995ee','Exact existing tools snapshot required')
    require(sha256(BRIDGE)==BRIDGE_HASH and sha256(CXX)==CXX_HASH,'Qualified helper/compiler changed')
    OUTPUT.mkdir(exist_ok=False)
    started=time.monotonic();workspace=None
    record=dict(schema='voxshift-selector43-matched-synthetic-result-v1',status='preflight',modes={},
        source_or_audio_transformation=False,plugin_render=False,device_action=False,timing_scored=False,hysteresis_used=False)
    original_handler=signal.getsignal(signal.SIGALRM);signal.signal(signal.SIGALRM,deadline);signal.alarm(180)
    resource.setrlimit(resource.RLIMIT_CORE,(0,resource.getrlimit(resource.RLIMIT_CORE)[1]))
    try:
        spec=importlib.util.spec_from_file_location('selector43_frozen_bridge',BRIDGE)
        bridge=importlib.util.module_from_spec(spec);sys.modules[spec.name]=bridge;spec.loader.exec_module(bridge)
        preserve=bridge.historical();arm=json.loads(ARM_PLAN.read_text())
        require(preserve.inventory(ORIGINAL)==arm['role']['source_inventory'],'Protected original source differs')
        headers=preserve.inventory(HEADERS)
        require(headers==arm['installed_candidate']['header_inventory'],'Published58 header snapshot differs')
        with audio_workspace() as workspace:
            preserve.BASE=arm['source_checkpoint'];sdk=preserve.export_source(workspace,False)
            shutil.copyfile(ORIGINAL/'LowLatencyVoiceEngine.h',sdk/'plugins/VoxShift/src/LowLatencyVoiceEngine.h')
            include=workspace/'include-published58';shutil.copytree(HEADERS,include)
            role=bridge.bind_role('heap1',sdk,include,shared_pin=PIN,candidate_pin=PIN,candidate_headers=headers)
            probes=workspace/'probes';probes.mkdir()
            probe=probes/PROBE.name;fixture=probes/'fixture-reference.cpp'
            shutil.copyfile(PROBE,probe);shutil.copyfile(FIXTURE,fixture)
            base=['-std=c++17','-O2','-Wall','-Wextra',*role.flags]
            modes={}
            for mode in ['production','off']:
                arithmetic=[] if mode=='production' else ['-ffp-contract=off']
                modes[mode]=dict(reference_flags=[*base,*arithmetic,'-MD','-MF',str(OUTPUT/(mode+'-replay1.d'))],
                    candidate_flags=[*base,*arithmetic,'-MD','-MF',str(OUTPUT/(mode+'-replay2.d'))])
            plan=dict(schema='voxshift-selector43-matched-synthetic-plan-v1',recipe_sha256=sha256(__file__),
                source_build_plan_sha256=sha256(ARM_PLAN),bridge_sha256=BRIDGE_HASH,role=bridge.role_record(role),
                compiler=dict(path=str(CXX),sha256=sha256(CXX),version=subprocess.check_output([str(CXX),'--version'],text=True,timeout=15)),
                python=dict(path=str(Path(sys.executable).absolute()),sha256=sha256(sys.executable)),tools=toolchain(),
                build_api_sha256=sha256(cpp.__file__),
                probe=dict(path=str(PROBE),sha256=sha256(PROBE)),fixture_reference=dict(path=str(FIXTURE),sha256=sha256(FIXTURE)),
                copied_probe_sha256=sha256(probe),copied_fixture_sha256=sha256(fixture),modes=modes,
                selected_shared_pin=PIN,all64_headers=headers,
                methods=dict(comparison='Two independent tracker instances within each fixed case; earliest-near-global versus firstThreshold',
                    settings='Same current rate/window floor,65..1000Hz,.15 raw YIN,.90 confirmation,two35cent estimates,preferStableYinOnCrossingConflict=true',
                    rates=[44100,48000],supplemental_rate=192000,primary_cases=80,supplemental_cases=4,legacy_adverse_cases=6,
                    total_cases_per_program=90,full_replay_per_FP=2,body_seconds=.12,appended_zero_tail_seconds=.04,
                    channels='Two independent filtered streams, R phase+0.5cycle and amplitude×.81; not a guided/common stereo-reference engine test',
                    filters='Actual RealtimeEngine::section and actual Section::tick via existing test-only friend; HP80/LP10000 capped.475rate, production float-pi precision',
                    prior_attempt='selector-synthetic01 retains original26-case helper full-double-tau filter scope; corrected here without changing fixtures',
                    decision_proof='Every selected/confirmed numeric bit, availability/source and evidence-clock/support field compared per tick; ambiguity/agreement diagnostic mismatches separate',
                    extra_vibrato='220Hz,5Hz35cent sinusoidal true-frequency modulation',extra_invalid='NaN and17 injected after filter atbody1/3and2/3',
                    raw_proof='Every raw RollingYinResult field/window/history/clock each tick, normalized full curve at every publication/first/reset; source only mutates curve at those events',
                    scalar_bit_equality=True,quality='Retain original20cent counts plus35cent and octave markers, active inconclusive and all startup/tail rows; no universal pass assumed',
                    legacy='Only explicit48k W512 adverse controls at65/110/220; never substitute for matched W704/768 main cohort'),
                phase_bound_seconds=180,per_process_timeout_seconds=40,consumer_build=False,generated_audio=False,hysteresis=False,
                compiled_source='Exact pre-hysteresis original16source; no candidate confidence code',
                compare_programs_metadata_scope='Its automatic runtime_headers_sha256 describes a788 tools; actual compiled58 identities are this plan and compiler dependency proof')
            write_json(OUTPUT/'plan.json',plan);record['plan_sha256']=sha256(OUTPUT/'plan.json')
            write_json(OUTPUT/'result.json',record)
            shutil.copyfile(__file__,OUTPUT/Path(__file__).name);shutil.copyfile(PROBE,OUTPUT/PROBE.name);shutil.copyfile(FIXTURE,OUTPUT/'fixture-reference.cpp')
            for mode,options in modes.items():
                result=compare_programs(probe,[role.sdk/'plugins/VoxShift/src',include],
                    [role.sdk/'plugins/VoxShift/src',include],compiler=str(CXX),
                    flags=options['reference_flags'],candidate_flags=options['candidate_flags'],timeout=40.)
                summaries=[]
                for variant in result['variants']:
                    summary=json.loads(variant['stderr']);summaries.append(summary)
                    require(summary['case_count']==90 and len(summary['cases'])==90,'Fixed case grid incomplete')
                    name=variant['variant'];path=OUTPUT/(mode+'-'+name+'-summary.json');write_json(path,summary)
                    variant['stderr_summary_file']=str(path);variant['stderr_summary_sha256']=sha256(path)
                    variant.pop('stderr')
                    dep=OUTPUT/(mode+('-replay1.d' if name=='reference' else '-replay2.d'))
                    variant['dependency_proof']=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe),fixture:sha256(fixture)})
                    require('AdaptiveVoiceTracker.h' in variant['dependency_proof']['actual_dependencies']['source'],'Actual tracker source missing')
                    require('dsp_lab/runtime_blocked_yin.hpp' in variant['dependency_proof']['actual_dependencies']['shared'],'Actual backend6 header missing')
                record['modes'][mode]=result;write_json(OUTPUT/'result.json',record)
                require(result['equal'] and summaries[0]==summaries[1],'Exact whole-study own replay differs')
                require(all(s['raw_proof']['mismatches']==0 for s in summaries),'Matched raw YIN/curve proof failed')
            require(sha256(OUTPUT/'plan.json')==record['plan_sha256'],'Frozen plan changed')
            require(preserve.inventory(ORIGINAL)==role.source_inventory and preserve.inventory(HEADERS)==headers,'Bound source/header origin changed')
            record.update(status='both_FP_matched_selectors_and_exact_raw_curves_completed',own_replays_exact=True,
                raw_results_and_curves_exact=True,quality_is_case_specific=True,no_policy_promoted=True)
    except BaseException as error:
        record.update(status='failure_retained',error=repr(error))
        if hasattr(error,'stderr'):record['failure_stderr']=str(error.stderr)
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,original_handler)
        record.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=workspace is not None and not workspace.exists())
        write_json(OUTPUT/'result.json',record)
    print(json.dumps(dict(status=record['status'],plan_sha256=record['plan_sha256'],workspace_removed=record['owned_workspace_removed'])))


if __name__=='__main__':main()
