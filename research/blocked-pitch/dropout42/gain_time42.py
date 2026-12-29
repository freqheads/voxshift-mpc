"""Prospective installed-role350us versus10ms model-gain signal diagnosis.

prepare freezes identical production source/support/shared headers and a copied
observer whose CLI whitelist additionally permits.010 seconds. No engine patch
is applied. Separate expiring root grants authorize build/run. The fixed five
fixtures are the earlier gain study's Splice02/04, steady220, AM220 and identity
AM220. DSP Lab owns process transport, workspaces, metrics and provenance.

Every10/50ms source-aligned RMS window contributes to aggregate distributions;
no dense voice envelope, trace or audio is retained. Wet is pre-drive; final
output includes drive/DC/mix/accepted output gain. This is native signal
diagnosis, without CPU, perceptual, production, device or release claims.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import resource
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import harmonic_components, rms
from dsp_lab.provenance import ArtifactSnapshot, write_json
from dsp_lab.workspace import audio_workspace, run_case


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HELPERS = {
    HERE / 'confidence_release42.py': '3b29d9eac6229a028eb09f9933b09c65c8fba6df969698ec6113053087003130',
    HERE / 'gain_ablation42.py': 'a86cc8b05ab49e615000759ecd94630dbadaa9eea01437b0bf07861940872b4d',
    HERE / 'diagnostic42.py': '6a5432ea100e624cc30006b0bad6a65a01d1090204533d96129f33e405058c6b',
    HERE / 'diagnostic42_splice.py': '29544b69c972cd74e85a6956dba86f18560abdc9e5aca234542c128832253e4e',
    HERE.parent / 'worker41/loading41.py': 'a9c241b853b591db4a02d3a2f93ad432f93437ed911a79beb6750e3827c6f08c',
    REPO / 'comparison/pitch_guard_vocals.py': 'ae9024330f7a0dc26bfeaaa5ab93a6a52fdc9171a069ccb43d43985a1793ad16',
}
with ArtifactSnapshot() as _snapshot:
    for _path,_sha in HELPERS.items():
        if _snapshot.sha256(_path) != _sha:
            raise ValueError('Frozen gain-time helper changed: ' + str(_path))
_spec = importlib.util.spec_from_file_location('voxshift_gain_time42_level_helpers',HERE/'confidence_release42.py')
levels = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = levels
_spec.loader.exec_module(levels)
old,splice = levels.old,levels.splice
# The historical gain recipe contains ordinary imports. Bind their exact
# verified modules before importing it, then restore its historical sys.path
# insertion. No module search or mutable sibling source supplies these helpers.
sys.modules['diagnostic42'] = old
sys.modules['diagnostic42_splice'] = splice
_path_before = list(sys.path)
try:
    _spec = importlib.util.spec_from_file_location('voxshift_gain_time42_existing_fixtures',HERE/'gain_ablation42.py')
    gain = importlib.util.module_from_spec(_spec)
    sys.modules[_spec.name] = gain
    _spec.loader.exec_module(gain)
finally:
    sys.path[:] = _path_before
old.require(gain.old is old and gain.splice is splice,'Historical fixture modules escaped explicit bindings')

require,identity,inventory,read_bound = old.require,old.identity,old.inventory,old.read_bound
RATE,BLOCK = 44100,128
ROLE_SETTINGS = (
    dict(role='installed350us',id='installed110',minimum_render_pitch_hz=110.,model_gain_seconds=.00035),
    dict(role='gain10ms',id='gain10ms',minimum_render_pitch_hz=110.,model_gain_seconds=.010),
)
ARTIFACTS = Path('/private/tmp/voxshift-dropout42-gain-time-active01')
ALLOWED_DIFFERENCES = set(gain.EXCLUDED) | {'model_gain_l','model_gain_r'}
WHITELIST_BEFORE = '(am==.00035||am==.002)'
WHITELIST_AFTER = '(am==.00035||am==.002||am==.010)'
FIXTURE_IDS = ('splice-02','splice-04','steady220','am220','identity-am220')


def binding():
    for path,sha in HELPERS.items():
        require(identity(path)['sha256'] == sha,'Bound gain-time helper changed')
    plan_id,plan,installed = gain.binding()
    require(plan['rate'] == RATE and plan['block'] == BLOCK and len(installed['flags']) == 32 and
            installed['candidate']['identity']['toolchain']['source_commit'] == old.PIN,
            'Installed fixed44100/128/32flags/58pin required')
    return plan_id,plan,installed


def observer_source(original):
    require(original.count(WHITELIST_BEFORE) == 1,'Unique original model-gain CLI whitelist required')
    return original.replace(WHITELIST_BEFORE,WHITELIST_AFTER,1)


def prepare(args):
    tools = old.tools()
    base_id,base,installed = binding()
    out = old.output(args.output)
    freeze = out/'freeze/installed-source'
    shutil.copytree(Path(installed['freeze'])/old.SOURCE_RELATIVE,freeze/old.SOURCE_RELATIVE)
    shutil.copytree(Path(installed['freeze'])/'framework',freeze/'framework')
    shared_root = out/'freeze/shared/include'
    shutil.copytree(installed['candidate']['identity']['include'],shared_root)
    probe = out/'freeze/gain_time42_probe.cpp'
    probe.write_text(observer_source(Path(installed['frozen_probe']['path']).read_text()))
    roles = []
    for settings in ROLE_SETTINGS:
        role = copy.deepcopy(installed)
        role.update(id=settings['role'],freeze=str(freeze),frozen_probe=identity(probe),settings=settings)
        role['candidate']['identity']['include'] = str(shared_root)
        role['candidate']['headers'] = inventory(shared_root)
        levels.check_role(role)
        require(inventory(freeze/old.SOURCE_RELATIVE) == installed['source_inventory'] and
                inventory(freeze/'framework') == installed['framework_inventory'] and
                role['candidate']['headers'] == installed['candidate']['headers'],
                'Model-gain settings experiment must not patch source/support/shared headers')
        roles.append(role)
    fixture_bindings = []
    for name,source,controls,source_binding in gain.fixtures(base):
        fixture_bindings.append(dict(id=name,frames=len(source),padding_frames=(-len(source))%BLOCK,
            decoded_f32_sha256=old.decoded_hash(source),controls=controls,source=source_binding))
        del source
    require(tuple(v['id'] for v in fixture_bindings) == FIXTURE_IDS,'Exact earlier five-fixture cohort required')
    plan = dict(schema='voxshift-dropout42-gain-time-plan-v1',status='source_frozen_before_build_or_render',
        recipe=identity(__file__),probe=identity(probe),original_probe=installed['frozen_probe'],
        helpers=[identity(path) for path in HELPERS],tools=tools,base_plan=base_id,roles=roles,
        sdk_observer=base['sdk_observer'],installed_sdk=installed['sdk_library'],fixtures=fixture_bindings,
        rate=RATE,block=BLOCK,model_gain_seconds=[.00035,.010],controls=base['controls'],
        source_policy='No production or frozen engine patch. Near-global selector/gate110/phase flags and all32flags/58headers unchanged. Only copied CPP CLI whitelist additionally permits.010.',
        equality='Complete padded baseline TRACE0=TRACE1=actual installed SDK; candidate TRACE0=TRACE1. All non-gain/non-audio trace columns exact across roles.',
        changed_trace_columns_allowed=sorted(ALLOWED_DIFFERENCES),
        level_policy=dict(window_frames=list(levels.LEVEL_WINDOWS),milliseconds=[10.,50.],alignment_frame=0,
            all_full_windows_counted=True,partial_tail='Original-prefix final partial support counted separately from full windows',
            relative_change='Wet/source and final/source20log10 RMS; both neighboring source windows active>=-45dBFS',
            association='Union neighbor windows around eligibility losses from either role, same support for both',
            correction='Pre-drive wet minus dry, all original frames, no gain/phase/delay fitting',
            dense_envelopes_retained=False),
        pre_drive_final_policy='wet_l/r are Float-narrowed sum before rationalDrive/DC/mix/output gain; output_l/r are final accepted output. Report both, without compensating gain.',
        identity_policy='Wet must equal complete padded input bitwise. Final must equal Float(input*actual accepted gain), including tiny Float parameter-mapping gain deviation; both roles exact.',
        synthetic_policy='Reuse exact earlier gain study generators, stereo gains, levels, phases and RNG order without modification; desired basis110Hz for shifted,220Hz for identity.',
        framing_policy='Append declared0..127zeros only to complete128. Exact PCM guards include suffix. Original-prefix metrics and suffix separately reported.',
        root_release_schema=old.RELEASE_SCHEMA,root_release_scope=old.SCOPE,artifact_directory=str(ARTIFACTS),
        limits=['Finite native signal diagnosis','No CPU/perceptual/production/device claim','No phase/HP/gate/selector/hysteresis change'],
        audio_retained=False,dense_trace_retained=False,reserved07_08_opened=False,device_action=False,timing_scored=False)
    shutil.copyfile(__file__,out/Path(__file__).name)
    write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=identity(out/'plan.json'))))


def preflight(path):
    plan_id,plan = read_bound(path)
    base_id,base,installed = binding()
    require(plan['schema'] == 'voxshift-dropout42-gain-time-plan-v1' and plan['rate'] == RATE and plan['block'] == BLOCK and
            plan['base_plan'] == base_id and plan['controls'] == base['controls'] and
            plan['model_gain_seconds'] == [.00035,.010] and
            [v['id'] for v in plan['fixtures']] == list(FIXTURE_IDS) and
            plan['changed_trace_columns_allowed'] == sorted(ALLOWED_DIFFERENCES), 'Exact gain-time plan required')
    require(identity(__file__) == plan['recipe'] and old.tools() == plan['tools'],'Recipe/tools changed')
    for key in ('probe','original_probe','sdk_observer','installed_sdk','base_plan'):
        require(identity(plan[key]['path']) == plan[key],'Bound source/SDK identity changed')
    for helper in plan['helpers']:
        require(identity(helper['path']) == helper,'Bound import changed')
    require(Path(plan['probe']['path']).read_text() == observer_source(Path(installed['frozen_probe']['path']).read_text()),
            'Copied observer differs beyond CLI whitelist')
    require(len(plan['roles']) == 2 and [r['settings'] for r in plan['roles']] == list(ROLE_SETTINGS), 'Exact two smoothing roles required')
    for role in plan['roles']:
        levels.check_role(role)
        require(role['source_inventory'] == installed['source_inventory'] and role['framework_inventory'] == installed['framework_inventory'] and
                role['candidate']['headers'] == installed['candidate']['headers'] and role['flags'] == installed['flags'],
                'Unchanged source/support/header/32flag closure required')
    return plan_id,plan


def build(args):
    plan_id,plan = preflight(args.plan)
    grant_id,grant = old.release(args.release,'build',plan_id,plan)
    require(not ARTIFACTS.exists(),'Fresh owned gain-time binary directory required')
    out = old.output(args.output)
    report = dict(schema='voxshift-dropout42-gain-time-build-v1',status='started',plan=plan_id,root_release=grant_id,
                  builds=[],target_loaded=False,device_action=False,owned_build_workspace_removed=False)
    copied,work = [],None
    try:
        with audio_workspace() as work:
            # Source and settings CLI are shared: two TRACE variants are enough
            # for both smoothing roles, rather than compiling redundant copies.
            role = plan['roles'][0]
            for traced in (0,1):
                require(preflight(args.plan) == (plan_id,plan),'Build preflight changed')
                old.release(args.release,'build',plan_id,plan)
                target = work/('gain-time42-trace'+str(traced)); dep = out/(target.name+'.d')
                argv = [role['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*role['flags'],
                    '-D'+old.TRACE_MACRO+'='+str(traced),'-I'+str(Path(role['freeze'])/old.SOURCE_RELATIVE),
                    '-I'+str(Path(role['freeze'])/'framework'),'-I'+role['candidate']['identity']['include'],
                    '-MD','-MF',str(dep),role['frozen_probe']['path'],'-o',str(target)]
                row = dict(trace=bool(traced),argv=argv,status='child_started'); report['builds'].append(row)
                write_json(out/'result.json',report)
                child = run_case(argv,capture_output=True,text=True,timeout=old.remaining(grant))
                row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                child.check_returncode(); row['dependencies'] = old.prove_dependencies(dep,role)
                ARTIFACTS.mkdir(exist_ok=True); destination = ARTIFACTS/target.name
                shutil.copy2(target,destination); copied.append(destination)
                row.update(status='built_not_run',executable=identity(destination))
        report['status'] = 'two_shared_cli_probes_built_not_run'
    except BaseException as error:
        report.update(status='failure_retained',error=repr(error))
        for path in copied:
            if path.exists(): path.unlink()
        if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()): ARTIFACTS.rmdir()
        raise
    finally:
        report['owned_build_workspace_removed'] = work is not None and not work.exists()
        write_json(out/'result.json',report)


def fullband_stems(data,index):
    dry = np.asarray(data[:,[index['dry_l'],index['dry_r']]])
    wet = np.asarray(data[:,[index['wet_l'],index['wet_r']]])
    final = np.asarray(data[:,[index['output_l'],index['output_r']]])
    correction = wet-dry
    result = dict(frames=len(data),pre_drive_wet=splice.audio_scalars(wet),final_output=splice.audio_scalars(final),
        correction_pre_drive_wet_minus_dry=splice.audio_scalars(correction),channels=[])
    for ch in (0,1):
        result['channels'].append(dict(dry_rms=rms(dry[:,ch],dtype=np.float64),wet_rms=rms(wet[:,ch],dtype=np.float64),
            final_rms=rms(final[:,ch],dtype=np.float64),correction_rms=rms(correction[:,ch],dtype=np.float64),
            correction_absolute_samples=old.distribution(np.abs(correction[:,ch])),
            wet_absolute_samples=old.distribution(np.abs(wet[:,ch])),final_absolute_samples=old.distribution(np.abs(final[:,ch])),
            wet_above_unity_frames=int(np.count_nonzero(np.abs(wet[:,ch])>1.)),
            final_above_unity_frames=int(np.count_nonzero(np.abs(final[:,ch])>1.))))
    return result


def run(args):
    plan_id,plan = preflight(args.plan); build_id,built = read_bound(args.build_result)
    require(built['schema'] == 'voxshift-dropout42-gain-time-build-v1' and built['plan'] == plan_id and
            built['status'] == 'two_shared_cli_probes_built_not_run','Exact shared CLI probe build required')
    grant_id,grant = old.release(args.release,'run',plan_id,plan,build_id)
    binaries = {int(row['trace']):row['executable'] for row in built['builds']}
    require(set(binaries) == {0,1} and all(identity(v['path']) == v for v in binaries.values()),'Actual CLI probe identity differs')
    out = old.output(args.output)
    report = dict(schema='voxshift-dropout42-gain-time-result-v1',status='started',plan=plan_id,build=build_id,
        root_release=grant_id,cases=[],audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False,
        reserved07_08_opened=False,owned_active_binaries_removed=False)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]))
        _,base,_ = binding()
        for fixture,(name,source,controls,source_binding) in zip(plan['fixtures'],gain.fixtures(base),strict=True):
            require(preflight(args.plan) == (plan_id,plan),'Run preflight changed')
            require(name == fixture['id'] and len(source) == fixture['frames'] and controls == fixture['controls'] and
                    old.decoded_hash(source) == fixture['decoded_f32_sha256'] and source_binding == fixture['source'],
                    'Exact earlier fixture samples/settings changed')
            if name in ('splice-02','splice-04'):
                clip = next(c for c in base['clips'] if c['id'] == name)
                require(splice.source_binding(splice.records()[name]) == {key:clip[key] for key in ('id','sha256','bytes','frames')},
                        'Original local source identity changed')
            padding = fixture['padding_frames']; transport = np.pad(source,((0,padding),(0,0)))
            case = dict(id=name,source=source_binding,original_frames=len(source),framing_zero_frames=padding,
                        controls=controls,roles=[],child_calls=[],owned_case_workspace_removed=False)
            report['cases'].append(case); write_json(out/'result.json',report)
            scratch = None
            try:
                with audio_workspace() as scratch:
                    c = controls; sdkmeta_path = scratch/'sdk.json'
                    argv = [plan['sdk_observer']['path'],plan['installed_sdk']['path'],str(RATE),str(BLOCK),str(sdkmeta_path),
                        str(c['Pitch']),str(c['Formant']),'0',str(c['Drive']),str(c['Mode']),str(c['Mix']),
                        str(c['Bypass']),str(c['Link']),str(c['Output'])]
                    old.release(args.release,'run',plan_id,plan,build_id)
                    call = dict(role='installed-actual-sdk',argv=argv,status='child_started'); case['child_calls'].append(call)
                    write_json(out/'result.json',report)
                    sdk = render_float32(argv,transport,timeout=old.remaining(grant)); call['status'] = 'returned'
                    sdkmeta = json.loads(sdkmeta_path.read_text())
                    require(sdk.shape == transport.shape and sdkmeta['rate'] == RATE and sdkmeta['block'] == BLOCK and
                            sdkmeta['frames'] == len(transport) and sdkmeta['latency_samples'] == 0 and sdkmeta['timed'] is False and
                            sdkmeta['fp_environment']['all_observed_round_to_nearest'] and sdkmeta['fp_environment']['observed_caller_fpcr_preserved'],
                            'Actual installed SDK contract differs')
                    normalized = sdkmeta['normalized_controls']; accepted = [format(float(np.float32(v)),'.9g') for v in normalized]
                    traces,metas,losses = {},{},{}
                    window_rows = {width:{} for width in levels.LEVEL_WINDOWS}
                    for role in plan['roles']:
                        name = role['id']; settings = role['settings']; captures = {}; trace = scratch/(name+'.f64')
                        for traced in (0,1):
                            old.release(args.release,'run',plan_id,plan,build_id)
                            meta_path = scratch/(name+'-trace'+str(traced)+'.json')
                            argv = [binaries[traced]['path'],str(RATE),str(BLOCK),str(trace) if traced else '-',str(meta_path),
                                    *accepted,'110',format(settings['model_gain_seconds'],'.9g')]
                            call = dict(role=name,trace=bool(traced),argv=argv,status='child_started'); case['child_calls'].append(call)
                            write_json(out/'result.json',report)
                            captures[traced] = render_float32(argv,transport,timeout=old.remaining(grant)); call['status'] = 'returned'
                            meta = json.loads(meta_path.read_text())
                            splice.validate_engine(meta,traced,settings,normalized,len(transport))
                            require(captures[traced].shape == transport.shape and np.isfinite(captures[traced]).all(),'Complete finite role PCM required')
                        require(captures[0].tobytes() == captures[1].tobytes(),'TRACE0/TRACE1 altered complete role PCM')
                        if name == ROLE_SETTINGS[0]['role']:
                            require(captures[0].tobytes() == sdk.tobytes(),'Baseline differs from installed actual SDK; interpretation blocked')
                        columns = meta['trace_columns']; index = {v:i for i,v in enumerate(columns)}
                        require(trace.stat().st_size == len(transport)*len(columns)*8,'Complete native trace byte count required')
                        data = np.memmap(trace,mode='r',dtype=np.float64,shape=(len(transport),len(columns))); prefix = None
                        try:
                            require(np.array_equal(data[:,index['frame']],np.arange(len(transport))) and
                                    np.array_equal(data[:,index['observation_samples']],np.arange(1,len(transport)+1)), 'Exact source clock differs')
                            prefix = data[:len(source)]
                            row = dict(role=name,model_gain_seconds=settings['model_gain_seconds'],trace0_trace1_exact=True,
                                installed_actual_sdk_exact=True if name == ROLE_SETTINGS[0]['role'] else None,
                                output_sha256=old.decoded_hash(captures[1]),metadata=meta,
                                fullband_stems=fullband_stems(prefix,index),
                                framing_suffix=splice.audio_scalars(captures[1][len(source):]) if padding else dict(frames=0),
                                secondary_gain_step_context=gain.step_context(prefix,index))
                            row['secondary_gain_step_context']['applied_model_gain_by_channel'] = row['secondary_gain_step_context'].pop('calculated_shadow_gain_by_channel')
                            for width in levels.LEVEL_WINDOWS:
                                window_rows[width][name] = levels.level_windows(source,prefix,index,width)
                            losses[name] = levels.eligibility_losses(prefix,index).tolist()
                            if source_binding.get('identity_null'):
                                wet = np.asarray(data[:,[index['wet_l'],index['wet_r']]],dtype=np.float32)
                                accepted_gain = float(meta['engine_controls']['gain'])
                                expected = (transport.astype(np.float64)*accepted_gain).astype(np.float32)
                                row.update(identity_wet_input_exact=wet.tobytes() == transport.tobytes(),identity_accepted_gain=accepted_gain,
                                    identity_final_accepted_gain_exact=captures[1].tobytes() == expected.tobytes())
                                require(row['identity_wet_input_exact'] and row['identity_final_accepted_gain_exact'],
                                        'Identity wet/final accepted-gain unfitted oracle failed')
                                del wet,expected
                            if source_binding['source_kind'] == 'known-synthetic220Hz':
                                wet = np.asarray(prefix[:,[index['wet_l'],index['wet_r']]])
                                basis = 220. if source_binding.get('identity_null') else 110.
                                row['last_one_second_known_output_basis_hz'] = basis
                                row['last_one_second_known_harmonic_amplitudes'] = [np.abs(harmonic_components(wet,basis,RATE,
                                    start_frame=RATE,stop_frame=2*RATE,max_harmonics=4,channel=ch)).tolist() for ch in (0,1)]
                                del wet
                            case['roles'].append(row)
                        finally:
                            del prefix,data
                        traces[name],metas[name] = trace,meta
                        del captures
                    names = [v['role'] for v in ROLE_SETTINGS]
                    require(metas[names[0]]['trace_columns'] == metas[names[1]]['trace_columns'],'Role trace schemas differ')
                    columns = metas[names[0]]['trace_columns']; protected = [v for v in columns if v not in ALLOWED_DIFFERENCES]
                    keep = [columns.index(v) for v in protected]
                    a = np.memmap(traces[names[0]],mode='r',dtype=np.float64,shape=(len(transport),len(columns)))
                    b = np.memmap(traces[names[1]],mode='r',dtype=np.float64,shape=a.shape)
                    try:
                        mismatches = {v:0 for v in protected}
                        for start in range(0,len(transport),16384):
                            unequal = a[start:start+16384,keep].view(np.uint64) != b[start:start+16384,keep].view(np.uint64)
                            for field,total in zip(protected,np.count_nonzero(unequal,axis=0)):
                                mismatches[field] += int(total)
                        case['all_non_gain_non_audio_trace_bit_mismatches'] = mismatches
                        require(not any(mismatches.values()),'Gain-time change altered a protected tracking/model/capture/phase/control field')
                    finally:
                        del a,b
                    case['relative_level_eligibility_loss_associations'] = {str(width):levels.associate_union_windows(window_rows[width],losses,len(source),width)
                        for width in levels.LEVEL_WINDOWS}
                    if source_binding.get('identity_null'):
                        case['identity_two_role_output_exact'] = case['roles'][0]['output_sha256'] == case['roles'][1]['output_sha256']
                        require(case['identity_two_role_output_exact'],'Gain-time altered identity null complete output')
                    case['status'] = 'paired_gain_time_signal_diagnosis_complete'
                    del source,transport,sdk
            finally:
                case['owned_case_workspace_removed'] = scratch is not None and not scratch.exists()
                write_json(out/'result.json',report)
        report['status'] = 'five_fixture_two_role_gain_time_signal_diagnosis_complete'
    except BaseException as error:
        report.update(status='failure_retained',error=repr(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,old_core)
        report['cleanup_errors'] = []
        for value in binaries.values():
            path = Path(value['path'])
            try:
                if path.exists():
                    require(path.parent == ARTIFACTS and identity(path) == value,'Refuse changed/unowned binary cleanup')
                    path.unlink()
            except BaseException as error:
                report['cleanup_errors'].append(dict(path=str(path),error=repr(error)))
        try:
            if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()): ARTIFACTS.rmdir()
        except BaseException as error:
            report['cleanup_errors'].append(dict(path=str(ARTIFACTS),error=repr(error)))
        report['owned_active_binaries_removed'] = all(not Path(v['path']).exists() for v in binaries.values())
        write_json(out/'result.json',report)


def main():
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='phase',required=True)
    p = sub.add_parser('prepare'); p.add_argument('--output',type=Path,required=True); p.set_defaults(action=prepare)
    p = sub.add_parser('build'); p.add_argument('--plan',type=Path,required=True); p.add_argument('--release',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True); p.set_defaults(action=build)
    p = sub.add_parser('run'); p.add_argument('--plan',type=Path,required=True); p.add_argument('--build-result',type=Path,required=True)
    p.add_argument('--release',type=Path,required=True); p.add_argument('--output',type=Path,required=True); p.set_defaults(action=run)
    args = parser.parse_args(); args.action(args)


if __name__ == '__main__':
    main()
