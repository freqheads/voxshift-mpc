"""Source-first native47 composition. Prepare never opens media/reference rows.

Two actual SDK roles and TRACE0/1 guards precede all signal interpretation.
Existing Dropout42 helpers retain their globals, fixtures and private joins.
This optional unpublished selector experiment has no device/release entrypoint.
"""
from pathlib import Path
import argparse
import collections
import copy
import gzip
import importlib.util
import json
import math
import os
import resource
import shutil
import signal
import sys
import time

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import harmonic_components, rms
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
DROP = HERE.parent
REPO = DROP.parents[2]
OWN = REPO / 'evidence/blocked-pitch/dropout42'
SOURCE = Path('plugins/VoxShift/src')
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
PROVIDER_SHA = 'ee4947406d4df89cc49e79071927c1af03705501188c78ceaf8e9085f70f20d8'
TRACKER_SHA = '244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
ENGINE_SHA = '5758601d739b4286e52270e171ffda3aae16902e36d7c8c53aefc08ec2bd59ff'
GAIN_SHA = 'e9b9bf29a49c2774686a3f4ca54132fcebf62bdaf5df9b7199cecdf050cf37e2'
FIRST_SHA = 'a54ce507bcff4fbb7e679b70f9f61a65a706bccd5dbdc9f6dc02a07934e1c5bf'
SETTINGS = dict(id='installed110', minimum_render_pitch_hz=110., model_gain_seconds=.00035)
ROLE_IDS = ('api-old-global', 'refined-global')
PROVIDER_NAME = 'dsp_lab/runtime_parabolic_minimum.hpp'


def require(value, reason):
    if not value:
        raise ValueError(reason)


def identity(path):
    # Preserve a selected virtualenv interpreter's invocation path.
    path = Path(path).absolute()
    require(path.is_file(), 'Missing bound file: ' + str(path))
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def helpers():
    require(sha256(DROP / 'gain_time42.py') == GAIN_SHA, 'Sealed gain-time helper changed')
    require(sha256(DROP / 'diagnostic42_first_selector.py') == FIRST_SHA, 'Sealed first-selector helper changed')
    g = load(DROP / 'gain_time42.py', 'native47_sealed_gain_helpers')
    first = load(DROP / 'diagnostic42_first_selector.py', 'native47_sealed_first_helpers')
    bridge = load(REPO / 'research/blocked-pitch/worker41/heap_bridge41.py', 'native47_sealed_sdk_bridge')
    return g, first, bridge


def windows(rate):
    # C++ lround for positive x: 22.05 kHz deliberately uses 221 / 1103.
    return [int(math.floor(rate * seconds + .5)) for seconds in (.010, .050)]


def observer_source(text):
    old = '(rate==44100||rate==48000)'
    require(text.count(old) == 1, 'Unique direct observer rate whitelist required')
    text = text.replace(old, '(rate==22050||rate==44100||rate==48000)', 1)
    text = text.replace('Only explicit44100/48000 with fixed128 is in this plan',
                        'Native47 explicit22050/44100/48000 with fixed128')
    fields = (
        ('yin_integer_global_minimum', 'local.yinGlobalMinimum'),
        ('yin_refined_global_minimum', 'local.yinRefinedGlobalMinimum'),
        ('yin_selected_integer_lag', 'double(local.yinSelectedLag)'),
        ('yin_near_minimum_troughs', 'double(local.yinNearMinimumTroughs)'),
        ('selection_period_samples', 'local.fullRangeSelection.periodSamples'),
        ('selected_period_samples', 'local.selected.periodSamples'),
    )
    anchor = ' X("output_r",double(st.outputR))'
    require(text.count(anchor) == 1, 'Unique detached field-list suffix required')
    return text.replace(anchor, anchor + ' \\\n' + ' \\\n'.join(' X("' + n + '",' + v + ')' for n, v in fields), 1)


def sdk_observer_source(text):
    lines = text.splitlines(keepends=True)
    include = [line for line in lines if line.startswith('#include "') and 'host_sim.cpp' in line]
    require(len(include) == 1, 'One frozen SDK host include required')
    text = text.replace(include[0], '#include "host_sim.cpp"\n', 1)
    before = '(rate!=44100&&rate!=48000)'
    require(text.count(before) == 1, 'Unique existing SDK diagnostic rate guard required')
    return text.replace(before, '(rate!=22050&&rate!=44100&&rate!=48000)', 1).replace(
        'Dropout42 diagnostic requires44100or48000/128', 'Native47 diagnostic requires22050or44100or48000/128')


def prepare(args):
    g, first, bridge = helpers()
    old = g.old
    base_id, base = old.read_bound(OWN / 'splice-trace-plan01/plan.json')
    native_id, native = old.read_bound(OWN / 'trace-plan01/plan.json')
    gain_id, gain = old.read_bound(OWN / 'gain-time-plan01/plan.json')
    qualified_id, qualified = old.read_bound(REPO / 'evidence/blocked-pitch/worker41/loading-bridge-native03/result.json')
    qualified_role = next(b for b in qualified['builds'] if b['role']['name'] == 'heap1' and b['contraction'] == 'default')
    consumer_id, consumer = old.read_bound(args.consumer_plan)
    component_id, component = old.read_bound(args.component_result)
    require(component['status'] == 'original90_finite4_both_FP_own_replay_and_component_invariants_complete',
            'Reviewed successful component receipt required')
    receipt_id, receipt = old.read_bound(args.provider_receipt)
    require(receipt['status'] == 'affected_tests_passed' and receipt['returncode'] == 0 and
            receipt['identities']['src/dsp_lab/include/' + PROVIDER_NAME]['sha256'] == PROVIDER_SHA and
            sha256(args.provider_header) == PROVIDER_SHA, 'Final qualified provider required')
    require(consumer['shared_helper_binding']['sha256'] == PROVIDER_SHA and
            sha256(args.consumer_source / 'AdaptiveVoiceTracker.h') == TRACKER_SHA and
            sha256(args.consumer_source / 'LowLatencyVoiceEngine.h') == ENGINE_SHA, 'Final consumer binding differs')
    require(base['source_inventory'] == native['source_inventory'] == qualified_role['role']['source_inventory'] and
            base['flags'] == native['flags'] == qualified_role['role']['flags'] and len(base['flags']) == 32,
            'Installed original16 / flags32 source closure differs')
    require(old.inventory(base['candidate']['identity']['include']) == base['candidate']['headers'] ==
            qualified_role['role']['header_inventory'] and len(base['candidate']['headers']) == 64,
            'Published58 full64 headers differ')
    out = old.output(args.output)
    freeze = out / 'freeze'
    freeze.mkdir()
    historical_parent = freeze / 'historical-export'
    historical_parent.mkdir()
    preserve = bridge.historical()
    # Keep the historical export helper and its original BASE unchanged. The
    # entire selected source16 is then copied from the already-bound qualified
    # baseline; framework/scripts must independently match all34 support files.
    exported = preserve.export_source(historical_parent, False)
    raw_inventory = old.inventory(exported / SOURCE)
    qualified_source = Path(base['freeze']) / SOURCE
    require(old.inventory(qualified_source) == base['source_inventory'], 'Retained qualified source16 changed')
    heap_header = Path(base['freeze']) / SOURCE / 'LowLatencyVoiceEngine.h'
    require({k:identity(heap_header)[k] for k in ('sha256','bytes')} == base['source_inventory']['LowLatencyVoiceEngine.h'],
            'Retained qualified heap header differs')
    support = {p: old.inventory(exported / p) for p in ('framework', 'scripts')}
    require(support == qualified_role['role']['support_inventory'], 'Historical export support34 differs from qualified SDK')
    shutil.rmtree(exported / SOURCE)
    shutil.copytree(qualified_source, exported / SOURCE)
    manifest_binding = []
    for name in ('plugins/VoxShift/plugin.json','VERSION'):
        target = exported / name
        before = identity(target)
        child = run_case(['git','-C',str(REPO),'show',BASE+':'+name], capture_output=True,
                         env=dict(os.environ,GIT_NO_LAZY_FETCH='1'), timeout=30)
        child.check_returncode()
        changed = target.read_bytes() != child.stdout
        if changed:
            target.write_bytes(child.stdout)
        manifest_binding.append(dict(path=name,explicit_revision=BASE,historical_bytes={k:before[k] for k in ('sha256','bytes')},
                                     replaced_to_explicit_revision=changed,final_identity=identity(target)))
    support = {p: old.inventory(exported / p) for p in ('framework', 'scripts')}
    require(old.inventory(exported / SOURCE) == base['source_inventory'] and
            support == qualified_role['role']['support_inventory'], 'Full frozen SDK export differs')
    include = freeze / 'include'
    shutil.copytree(base['candidate']['identity']['include'], include)
    shutil.copyfile(args.provider_header, include / PROVIDER_NAME)
    headers = old.inventory(include)
    expected = copy.deepcopy(base['candidate']['headers'])
    expected[PROVIDER_NAME] = {k: identity(args.provider_header)[k] for k in ('sha256', 'bytes')}
    require(headers == expected and len(headers) == 65, 'Optional overlay changed another shared header')
    roles = []
    for name in ROLE_IDS:
        sdk = freeze / name
        shutil.copytree(exported, sdk)
        shutil.copyfile(args.consumer_source / 'AdaptiveVoiceTracker.h', sdk / SOURCE / 'AdaptiveVoiceTracker.h')
        if name == ROLE_IDS[1]:
            shutil.copyfile(args.consumer_source / 'LowLatencyVoiceEngine.h', sdk / SOURCE / 'LowLatencyVoiceEngine.h')
        actual = old.inventory(sdk / SOURCE)
        wanted = copy.deepcopy(base['source_inventory'])
        wanted['AdaptiveVoiceTracker.h'] = actual['AdaptiveVoiceTracker.h']
        if name == ROLE_IDS[1]:
            wanted['LowLatencyVoiceEngine.h'] = actual['LowLatencyVoiceEngine.h']
        require(actual == wanted, 'Source role differs beyond declared new API / consumer opt-in')
        roles.append(dict(id=name, sdk=str(sdk), source_inventory=actual, support_inventory=support))
    require([k for k in roles[0]['source_inventory'] if roles[0]['source_inventory'][k] != roles[1]['source_inventory'][k]] ==
            ['LowLatencyVoiceEngine.h'], 'Roles must differ only in opt-in consumer header')
    probe = freeze / 'native47_probe.cpp'
    probe.write_text(observer_source((DROP / 'diagnostic42_probe.cpp').read_text()))
    sdk_source = OWN / 'observer48-native01/deephouse42-sdk48.cpp'
    sdk_probe = freeze / 'native47_sdk.cpp'
    sdk_probe.write_text(sdk_observer_source(sdk_source.read_text()))
    fixtures = [dict(clip, native_rate=44100, source_kind='development-original', controls=base['controls']) for clip in base['clips']]
    for clip in native['clips']:
        fixtures.append(dict(clip, frames=clip['original_shape'][0], padding_frames=clip['framing_zero_padding'],
                             native_rate=48000, source_kind='user-original', controls=base['controls']))
    for rate, frequency, harmonics in ((44100, 220., 20), (22050, 800., 5)):
        for phase in (0., .25):
            body, tail = (int(math.floor(rate * seconds + .5)) for seconds in (.24, .04))
            frames = body + tail
            fixtures.append(dict(id=f'equal{harmonics}-Fs{rate}-F0{int(frequency)}-phase' + ('0' if phase == 0 else '025'),
                source_kind='finite-harmonic-witness', native_rate=rate, fundamental_hz_metrics_only=frequency,
                expected_output_hz_metrics_only=frequency / 2., equal_harmonics=harmonics, phase_cycles=phase,
                body_frames=body, tail_frames=tail, frames=frames, padding_frames=(-frames) % 128,
                transport_frames=frames + (-frames) % 128, controls=base['controls']))
    for fixture in gain['fixtures']:
        if fixture['id'] in ('steady220', 'identity-am220'):
            fixtures.append(dict(fixture, native_rate=44100, source_kind='existing-gain-control',
                expected_output_hz_metrics_only=220. if fixture['id'] == 'identity-am220' else 110.))
    fixture_ids = [f'splice-{i:02d}' for i in range(1,7)] + ['vocal-0','vocal-1',
        'equal20-Fs44100-F0220-phase0','equal20-Fs44100-F0220-phase025',
        'equal5-Fs22050-F0800-phase0','equal5-Fs22050-F0800-phase025','steady220','identity-am220']
    require([f['id'] for f in fixtures] == fixture_ids and len(set(fixture_ids)) == 14,
            'Exact ordered eight originals + four witnesses + two frozen controls required')
    for fixture in fixtures:
        fixture.setdefault('transport_frames',fixture['frames']+fixture['padding_frames'])
        require(fixture['padding_frames']==(-fixture['frames'])%128 and
                fixture['transport_frames']==fixture['frames']+fixture['padding_frames'], 'Exact native framing differs')
    bound_sources = [DROP / 'gain_time42.py', DROP / 'diagnostic42_first_selector.py', DROP / 'diagnostic42_splice.py',
        DROP / 'diagnostic42.py', DROP / 'confidence_release42.py', DROP / 'gain_ablation42.py',
        Path(bridge.__file__), Path(bridge.historical().__file__), DROP / 'diagnostic42_probe.cpp', sdk_source,
        DROP / 'parabolic47-harness01/component47.cpp']
    plan = dict(schema='voxshift-parabolic47-native-source-plan-v1', status='source_frozen_not_built_loaded_or_rendered',
        recipe=identity(__file__), helpers=[identity(p) for p in bound_sources], tools=old.tools(),
        base_plan=base_id, native48_plan=native_id, gain_plan=gain_id, qualified_sdk_record=qualified_id,
        component_result=component_id, provider_header=identity(args.provider_header), provider_receipt=receipt_id,
        qualified_heap_header_overlay=dict(source=identity(heap_header),historical_export=raw_inventory['LowLatencyVoiceEngine.h'],
            qualified=base['source_inventory']['LowLatencyVoiceEngine.h']),
        sdk_export_composition=dict(unchanged_helper=identity(preserve.__file__),historical_helper_base=preserve.BASE,
            historical_source_inventory=raw_inventory,selected_qualified_source=str(qualified_source),
            all16_sources_replaced_from_bound_baseline=True,all34_support_files_equal_qualified=True,manifests=manifest_binding),
        consumer_plan=consumer_id, roles=roles, original_sdk=str(exported), original_source_inventory=base['source_inventory'],
        support_inventory=support, selected_include=str(include), header_inventory=headers,
        sdk_manifests=[identity(root / name) for root in [exported,*[Path(r['sdk']) for r in roles]]
                       for name in ('plugins/VoxShift/plugin.json','VERSION')],
        base_shared_pin=PIN, optional_header_provenance='Local unpublished prototype65 overlay; no installed pin or integration claim.',
        probes=dict(direct=identity(probe), sdk=identity(sdk_probe)), flags=base['flags'], compiler=base['compiler'],
        zig_python=identity(args.zig_python), fixtures=fixtures, fixture_ids=fixture_ids, settings=SETTINGS, block=128,
        original_sdk_library=base['sdk_artifacts']['library'], sdk_observers_original={
            '44100': base['sdk_artifacts']['probe'], '48000': native['sdk_artifacts']['probe']},
        references={'44100': base['input_pitch_reference'], '48000': native['input_pitch_reference']},
        controls=base['controls'], original_reference_rows_opened_during_prepare=False, private_media_opened_during_prepare=False,
        source_policy='New Adaptive header in both roles; original LowLatency API-old-global versus literal final opt-in. Gate110/gain350us/phase/envelope/settings/32flags remain unchanged.',
        equality='Each role complete TRACE0=TRACE1=its actual SDK. API-old-global actual SDK/direct must also equal original SDK complete PCM at every rate before metrics.',
        observer_policy='Direct copied observer: rate22050 whitelist and six read-only result columns. SDK copied observer: relative host include and rate22050 whitelist only. No other host/control code edits.',
        natural_policy='All eight originals native44100/48000, fixed128 Deep House wet100; no crop/resample/normalize/gain/phase/delay fitting. Reserved07/08 excluded.',
        witness_policy='Exact component scalar loop: A=.1*sqrt(2/H); sum h=1..H A*sin(tau*h*phase); phase+=F0/Fs; phase-=floor(phase); body240ms then40ms zeros. Python binary64 scalar math, then explicit Float32 narrowing and coherent duplicated L/R. This is not exact finite analysis-curve identity after narrowing or a hardware22050 claim.',
        control_policy='Exact existing DSP Lab time_axis/tone/stereo gain-control expressions; right=.7left, 2seconds, peak.125; identity-AM changes only predeclared controls. Frozen decoded hashes must match.',
        target_policy='Known intended output110/400Hz are observer-only projection bases; internal octave selection does not establish an output octave or audible switching.',
        framing='Append declared0..127zeros only for complete128 transport; full PCM guards include suffix; original-prefix and suffix metrics reported separately.',
        envelope_policy=dict(active_source_dbfs=-45., alignment_frame=0, all_full_windows=True,
            per_rate={str(r):[dict(frames=w, actual_ms=1000.*w/r) for w in windows(r)] for r in (44100,48000,22050)},
            integer_rounding='floor(Fs*seconds+.5), positive C++lround', adjacent_changes='Both source windows active; unfitted wet/source and final/source RMS dB change.',
            association='Same union of either role eligibility-loss neighboring windows; partial source-prefix supports separate; dense envelopes discarded.'),
        private_policy='Reuse original44100 aggregate+paired joins and original48000 aggregate join. Added48 paired wrapper reuses first-selector masks/accumulators with explicit48 support and duration conversion. Only high-confidence active full windows joined; inconclusive/final tails retained and never bridged; reference is not trueF0.',
        execution=dict(requires_separate_root_review=True, complete_wall_bound_seconds=240, per_process_timeout_seconds=60,
            per_process_limit_scope='Only explicit direct compiler and renderer child calls. Unchanged in-process SDK builder is covered by complete240-second phase bound; no separate60-second SDK descendant claim.',
            stderr_policy='Unchanged render_float32 inherits child stderr. Coordinator retains complete stdout/stderr centrally through its outer DSP Lab run_case(capture_output=True) receipt; adapter retains capture argv/status/metadata/errors.',
            core_soft_limit=0, contraction='production default', serial=True),
        audio_retained=False, dense_trace_retained=False, device_action=False, timing_scored=False,
        quality_promotion=False, production_or_pin_change=False)
    shutil.copyfile(__file__, out / 'native47.used.py')
    write_json(out / 'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=identity(out / 'plan.json'))))


def source_audio(fixture, g):
    """Execution-only decoding/generation. No F0 reference enters the engine."""
    kind, rate = fixture['source_kind'], fixture['native_rate']
    if kind == 'development-original':
        record = g.splice.records()[fixture['id']]
        require(g.splice.source_binding(record) == {k:fixture[k] for k in ('id','sha256','bytes','frames')},
                'Development original source bytes differ')
        source, warnings = g.splice.decode(record)
        require(warnings == fixture['decode_warning_count'], 'Original decoder warning count differs')
    elif kind == 'user-original':
        require(identity(fixture['original']['path']) == fixture['original'], 'User original bytes differ')
        source = read_float32_stereo(fixture['original']['path'], sample_rate=rate)
    elif kind == 'existing-gain-control':
        t = g.gain.time_axis(rate, 2 * rate)
        left = g.gain.tone(t, 220., .125)
        if fixture['id'] == 'identity-am220':
            left = left * (.65 + .35 * g.gain.tone(t, 5.))
        source = g.gain.stereo(left, .7 * left)
    else:
        require(kind == 'finite-harmonic-witness', 'Unplanned fixture generator')
        mono = np.zeros(fixture['frames'], dtype=np.float64)
        phase, count = fixture['phase_cycles'], fixture['equal_harmonics']
        amplitude = .1 * math.sqrt(2. / count)
        for n in range(fixture['frames']):
            value = 0.
            if n < fixture['body_frames']:
                for harmonic in range(1, count + 1):
                    value += amplitude * math.sin(math.tau * harmonic * phase)
            mono[n] = value
            phase += fixture['fundamental_hz_metrics_only'] / rate
            phase -= math.floor(phase)
        source = np.column_stack((mono, mono))
    source = np.ascontiguousarray(source, dtype='<f4')
    require(source.shape == (fixture['frames'], 2) and np.isfinite(source).all(), 'Complete finite original shape differs')
    expected = fixture.get('decoded_f32_sha256', fixture.get('decoded_sha256'))
    if expected:
        require(g.old.decoded_hash(source) == expected, 'Original/control decoded Float32 bytes differ')
    return source


def level_rows(source, data, index, width):
    # Same source-active / full-window formulas as the sealed gain-time helper;
    # width is explicit to keep each rate's actual native supports intact.
    count = len(source) // width
    rows = {name: [] for name in ('source_rms','wet_rms','output_rms','correction_rms')}
    for start in range(0, count * width, width):
        stop = start + width
        dry = np.asarray(data[start:stop, [index['dry_l'],index['dry_r']]])
        wet = np.asarray(data[start:stop, [index['wet_l'],index['wet_r']]])
        output = np.asarray(data[start:stop, [index['output_l'],index['output_r']]])
        for name, audio in (('source_rms',source[start:stop]),('wet_rms',wet),('output_rms',output),('correction_rms',wet-dry)):
            rows[name].append([rms(audio[:,ch], dtype=np.float64) for ch in (0,1)])
    rows = {name: np.asarray(values, dtype=np.float64).reshape(count,2) for name,values in rows.items()}
    rows['active'] = rows['source_rms'] >= 10. ** (-45. / 20.)
    for name in ('wet','output'):
        rows[name + '_relative_to_source_db'] = 20. * np.log10(np.maximum(rows[name+'_rms'],1.e-30) / np.maximum(rows['source_rms'],1.e-30))
    return rows


def aggregate_levels(rows_by_role, losses, frames, width, rate, old):
    count = frames // width
    union = sorted(set(int(v) for values in losses.values() for v in values))
    near = np.zeros(count, dtype=bool)
    for sample in union:
        for i in (sample//width-1,sample//width,sample//width+1):
            if 0 <= i < count:
                near[i] = True
    boundaries = near[1:] | near[:-1]
    report = dict(window_frames=width, actual_window_ms=width*1000./rate, total_full_windows=count,
        union_loss_count=len(union), union_neighbor_window_count=int(near.sum()),
        unassessed_partial_prefix_frames=frames % width, roles={})
    for role, rows in rows_by_role.items():
        subsets = {'all':np.ones(count,dtype=bool),'union_loss_neighbors':near,'outside_union_loss_neighbors':~near}
        active = rows['active'][1:] & rows['active'][:-1]
        changed = {'all':np.ones(max(0,count-1),dtype=bool),'union_loss_neighbors':boundaries,'outside_union_loss_neighbors':~boundaries}
        result = dict(full_window_counts={k:int(v.sum()) for k,v in subsets.items()},
            active_source_channel_window_counts={k:int(rows['active'][v].sum()) for k,v in subsets.items()},
            all_full_window_metric_distributions={name:{k:old.distribution(values[v].ravel()) for k,v in subsets.items()}
                for name,values in rows.items() if name != 'active'})
        for name in ('wet','output'):
            delta = np.abs(np.diff(rows[name+'_relative_to_source_db'],axis=0))
            result[name+'_relative_level_change_absolute_db'] = {k:old.distribution(delta[active & v[:,None]]) for k,v in changed.items()}
        report['roles'][role] = result
    return report


def scalar_columns(data, index):
    result = {}
    for name, i in index.items():
        values = data[:,i]
        finite = values[np.isfinite(values)]
        result[name] = dict(finite_frames=len(finite), nonfinite_frames=len(values)-len(finite),
            minimum=float(finite.min()) if len(finite) else None,
            maximum=float(finite.max()) if len(finite) else None,
            zero_frames=int(np.count_nonzero(values==0.)), changes=int(np.count_nonzero(values[1:]!=values[:-1])))
    return result


def paired48(trace_path, meta, fixture, reference, first, old):
    """Only new join wrapper: original48 validation plus unchanged joint masks."""
    require(meta['rate'] == 48000 and old.input_pitch_binding(reference['record']['path']) == reference,
            'Exact native48 reference required')
    with gzip.open(reference['record']['path'], 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    require(len(rows) == reference['rows'] == 1572, 'Original48 reference count differs')
    grouped = collections.defaultdict(list)
    for row in rows:
        i = row['window_index']
        require(row['schema'] == old.INPUT_PITCH_SCHEMA and row['source_id'] in ('vocal-0','vocal-1') and
            row['channel'] in (0,1) and type(i) is int and 0 <= i < 393 and
            row['start_frame'] == i*480 and row['stop_frame'] == i*480+3840 and row['center_frame'] == i*480+1920 and
            row['classification'] in ('high_confidence_active_periodicity','inconclusive'), 'Native48 support/schema differs')
        grouped[(row['source_id'],row['channel'])].append(row)
    require(len(grouped) == 4 and all(sorted(r['window_index'] for r in group) == list(range(393)) for group in grouped.values()),
            'Missing/duplicate original48 reference windows')
    count, frames = meta['trace_column_count'], meta['trace_rows']
    require(frames == fixture['transport_frames'] and Path(trace_path).stat().st_size == frames*count*8, 'Paired48 trace shape differs')
    data = np.memmap(trace_path,dtype='=f8',mode='r',shape=(frames,count))
    try:
        index = {name:i for i,name in enumerate(meta['trace_columns'])}
        result = dict(schema='voxshift-parabolic47-paired48-aggregates-v1',channels={},ground_truth=False,
            clock='Native48000 exact center/support; no interpolation or inconclusive bridging',
            overlap='80ms windows /10ms hops overlap8x; correlated repeated observations and censored run fragments')
        for channel in (0,1):
            counters = collections.Counter()
            groups = {name:first._firstselector_group() for name in ('all_reference_channel','analysis_channel_matched')}
            names = None
            previous = False
            for row in sorted(grouped[(fixture['id'],channel)],key=lambda r:r['window_index']):
                counters['all_reference_records'] += 1
                counters[row['classification']] += 1
                for marker in ('adjacent_large_jump','adjacent_near_octave_jump','adjacent_selected110_crossing'):
                    counters[marker] += int(row[marker])
                if row['classification'] != 'high_confidence_active_periodicity':
                    previous = False
                    continue
                hz = row['frequency_hz']
                require(row['yin_voiced'] is True and row['active_input'] is True and math.isfinite(hz) and
                    65. <= hz <= 1000. and math.isfinite(row['confidence']) and row['confidence'] >= .90, 'Reference label contradicts policy')
                counters['valid_without_adjacent_valid_predecessor'] += int(not previous)
                previous = True
                start, stop, center = row['start_frame'],row['stop_frame'],row['center_frame']
                window = data[start:stop]
                masks = first._firstselector_joint_masks(window,index,hz)
                names = tuple(masks)
                chosen = window[:,index['analysis_reference_channel']]
                require(np.isin(chosen,(0.,1.,2.)).all(), 'Analysis reference enum differs')
                first._firstselector_accumulate(groups['all_reference_channel'],masks,np.ones(stop-start,dtype=bool),center-start)
                first._firstselector_accumulate(groups['analysis_channel_matched'],masks,chosen==channel+1,center-start)
            require(names is not None, 'No conclusive original48 supports')
            summaries = {}
            for name, group in groups.items():
                item = first._firstselector_finalize(group,names)
                # Reuse all counts/distributions, but explicitly recompute the
                # two duration distributions from original integer frame lists.
                for key, raw in group['pairs'].items():
                    item['paired_support_events'][key]['per_window_longest_run_milliseconds'] = old.distribution(np.asarray(raw['longest_run_frames'])*(1000./48000))
                    item['paired_support_events'][key]['all_observed_run_fragment_milliseconds'] = old.distribution(np.asarray(raw['all_run_fragment_frames'])*(1000./48000))
                summaries[name] = item
            result['channels'][str(channel)] = dict(reference_counts=dict(counters),groups=summaries)
        require(old.input_pitch_binding(reference['record']['path']) == reference, 'Original48 reference changed during join')
        return result
    finally:
        del data


def synthetic_summary(data,index,fixture,g):
    rate = fixture['native_rate']
    body = fixture.get('body_frames',len(data))
    parts = {'whole_original':(0,len(data)), 'body':(0,body)}
    if body < len(data):
        parts['zero_tail'] = (body,len(data))
    result = dict(parts={}, nominal_output_basis_hz=fixture['expected_output_hz_metrics_only'],
        output_octave_not_inferred_from_tracker=True, reference_oracle=False)
    for name,(start,stop) in parts.items():
        section = data[start:stop]
        result['parts'][name] = dict(frames=stop-start,
            stems=g.fullband_stems(section,index),
            state_counts={key:int(np.count_nonzero(section[:,index[key]]==1.)) for key in
                ('full_range_ready','full_range_voiced','selection_voiced','confirmed_available','selected_available',
                 'render_eligible','render_confirmed','render_active','model_valid')},
            selected_hz=g.old.distribution(section[section[:,index['selected_available']]==1.,index['selected_hz']]),
            render_evidence_below_gate_frames=int(np.count_nonzero(section[:,index['render_evidence_hz']]<110.)))
    start = int(math.floor(rate*.12+.5)) if fixture['source_kind']=='finite-harmonic-witness' else rate
    result['projection_support'] = dict(start_frame=start,stop_frame=body,frames=body-start,
        rectangular_projection=True, finite_window_leakage_present=True, no_gain_delay_phase_fitting=True,stems={})
    for name,pair in (('wet',('wet_l','wet_r')),('output',('output_l','output_r')),
                      ('periodic',('periodic_l','periodic_r')),('innovation',('innovation_l','innovation_r'))):
        audio = np.asarray(data[:,[index[pair[0]],index[pair[1]]]])
        values = [harmonic_components(audio,fixture['expected_output_hz_metrics_only'],rate,
            start_frame=start,stop_frame=body,max_harmonics=4,channel=ch) for ch in (0,1)]
        result['projection_support']['stems'][name] = [[float(abs(v)) for v in row] for row in values]
    return result


def preflight(plan_path):
    g, first, bridge = helpers()
    plan_id, plan = g.old.read_bound(plan_path)
    require(plan['schema']=='voxshift-parabolic47-native-source-plan-v1' and identity(__file__)==plan['recipe'] and
            plan['settings']==SETTINGS and plan['block']==128 and len(plan['fixtures'])==14 and
            [f['id'] for f in plan['fixtures']]==plan['fixture_ids'] and len(set(plan['fixture_ids']))==14 and
            [r['id'] for r in plan['roles']]==list(ROLE_IDS), 'Reviewed native47 plan differs')
    for item in plan['helpers']:
        require(identity(item['path'])==item,'Source-bound helper changed')
    for key in ('base_plan','native48_plan','gain_plan','qualified_sdk_record','component_result','provider_header','provider_receipt','consumer_plan','zig_python','compiler'):
        require(identity(plan[key]['path'])==plan[key], 'Bound native47 input changed: '+key)
    require(g.old.tools()==plan['tools'] and g.old.inventory(plan['selected_include'])==plan['header_inventory'], 'Tools/shared65 snapshot changed')
    for value in plan['probes'].values():
        require(identity(value['path'])==value,'Frozen observer source changed')
    for value in plan['sdk_manifests']:
        require(identity(value['path'])==value,'Frozen SDK manifest/version changed')
    overlay=plan['qualified_heap_header_overlay']['source']
    require(identity(overlay['path'])==overlay,'Qualified heap overlay source changed')
    for role in plan['roles']:
        require(g.old.inventory(Path(role['sdk'])/SOURCE)==role['source_inventory'] and
                {p:g.old.inventory(Path(role['sdk'])/p) for p in ('framework','scripts')}==role['support_inventory'], 'Frozen role closure changed')
    require(identity(plan['original_sdk_library']['path'])==plan['original_sdk_library'], 'Original SDK library changed')
    return plan_id,plan,g,first,bridge


def execute(args):
    plan_id,plan,g,first,bridge=preflight(args.plan)
    require(plan_id['sha256']==args.reviewed_plan_sha, 'Root must review this exact source plan')
    old=g.old
    out=old.output(args.output)
    report=dict(schema='voxshift-parabolic47-native-result-v1',status='started',plan=plan_id,builds=[],cases=[],
        audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False,owned_workspace_removed=False)
    started=time.monotonic()
    prior_core=resource.getrlimit(resource.RLIMIT_CORE)
    prior_alarm=signal.getsignal(signal.SIGALRM)
    previous_env=dict(os.environ)
    work=None
    def alarm(signum,frame):
        raise TimeoutError('Native47 declared complete wall bound expired')
    def remaining():
        value=plan['execution']['complete_wall_bound_seconds']-(time.monotonic()-started)
        require(value>0.,'Native47 complete wall bound expired')
        return min(value,plan['execution']['per_process_timeout_seconds'])
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,prior_core[1]))
        signal.signal(signal.SIGALRM,alarm)
        signal.alarm(plan['execution']['complete_wall_bound_seconds'])
        with audio_workspace() as work:
            report['owned_workspace']=str(work)
            include=work/'include'
            shutil.copytree(plan['selected_include'],include)
            os.environ.update(PIP_NO_INDEX='1',PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(work/'zig-global'),
                ZIG_LOCAL_CACHE_DIR=str(work/'zig-local'),PATH=str(Path(plan['compiler']['path']).parent)+os.pathsep+previous_env.get('PATH',''))
            roles=[]
            for declared in plan['roles']:
                sdk=work/declared['id']
                shutil.copytree(declared['sdk'],sdk)
                role=bridge.Role(declared['id'],sdk,include,PIN,tuple(plan['flags']),declared['source_inventory'],
                                 plan['header_inventory'],declared['support_inventory'])
                row=dict(role=role.name,status='sdk_build_started',sdk_role=bridge.role_record(role),probes=[])
                report['builds'].append(row)
                write_json(out/'result.json',report)
                library,built=bridge.build_sdk_role(role,work,out,zig_python=plan['zig_python']['path'],contraction='default')
                _,qualified=old.read_bound(plan['qualified_sdk_record']['path'])
                expected=next(b for b in qualified['builds'] if b['role']['name']=='heap1' and b['contraction']=='default')['metadata']
                require(built['metadata']==expected,'Actual SDK13/7/UID metadata differs from qualified original')
                row.update(status='sdk_built',actual_sdk_build=built,sdk_library=identity(library))
                binaries={}
                for traced in (0,1):
                    probe=work/(role.name+'-probe.cpp')
                    if not probe.exists():
                        shutil.copyfile(plan['probes']['direct']['path'],probe)
                    binary=work/(role.name+'-trace'+str(traced))
                    dep=out/(binary.name+'.d')
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*role.flags,
                        '-D'+old.TRACE_MACRO+'='+str(traced),'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),
                        '-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    record=dict(trace=bool(traced),argv=argv,status='compile_started')
                    row['probes'].append(record)
                    write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=remaining())
                    record.update(status='compile_exited',returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                    child.check_returncode()
                    record.update(executable=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}))
                    binaries[traced]=binary
                roles.append((role,library,binaries))
                write_json(out/'result.json',report)
            sdk_probe=work/'native47_sdk.cpp'
            shutil.copyfile(plan['probes']['sdk']['path'],sdk_probe)
            sdk_binary=work/'native47-sdk'
            dep=out/'native47-sdk.d'
            sdk_role=roles[0][0]
            argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-I'+str(include),
                '-I'+str(sdk_role.sdk/'scripts/host-sim'),'-MD','-MF',str(dep),str(sdk_probe),'-o',str(sdk_binary)]
            report['sdk_observer_build']=dict(argv=argv,status='compile_started')
            write_json(out/'result.json',report)
            child=run_case(argv,capture_output=True,text=True,timeout=remaining())
            report['sdk_observer_build'].update(status='compile_exited',returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
            child.check_returncode()
            report['sdk_observer_build'].update(executable=identity(sdk_binary),
                dependencies=bridge.prove_dependencies(dep,sdk_role,extra_sources={sdk_probe:sha256(sdk_probe)}))
            for fixture in plan['fixtures']:
                require(preflight(args.plan)[:2]==(plan_id,plan),'Reviewed plan changed before native case')
                rate=fixture['native_rate']
                source=source_audio(fixture,g)
                transport=np.pad(source,((0,fixture['padding_frames']),(0,0)))
                c=fixture['controls']
                case=dict(id=fixture['id'],source_kind=fixture['source_kind'],native_rate=rate,status='started',
                    original_frames=len(source),framing_zero_frames=fixture['padding_frames'],
                    decoded_f32_sha256=old.decoded_hash(source),roles=[],captures=[],interpretation_blocked=True)
                report['cases'].append(case)
                losses={}
                envelopes={width:{} for width in windows(rate)}
                with audio_workspace() as scratch:
                    def capture(argv,meta_path,label):
                        record=dict(label=label,argv=argv,status='render_started',
                            stderr_inherited_shared_API=True,stderr_retention_owner='coordinator outer DSP Lab run_case receipt')
                        case['captures'].append(record)
                        write_json(out/'result.json',report)
                        try:
                            audio=render_float32(argv,transport,timeout=remaining())
                            meta=json.loads(meta_path.read_text())
                            record.update(status='render_complete',metadata=meta)
                            return audio,meta
                        except BaseException as error:
                            record.update(status='render_failure_retained',error_type=type(error).__name__,error=str(error))
                            raise
                        finally:
                            if meta_path.exists() and 'metadata' not in record:
                                try:
                                    record['metadata']=json.loads(meta_path.read_text())
                                except (ValueError,UnicodeError):
                                    record['incomplete_metadata_text']=meta_path.read_text(errors='replace')[:16384]
                            write_json(out/'result.json',report)
                    def sdk_capture(library,label):
                        meta_path=scratch/(label+'.json')
                        argv=[str(sdk_binary),str(library),str(rate),'128',str(meta_path),str(c['Pitch']),str(c['Formant']),'0',
                            str(c['Drive']),str(c['Mode']),str(c['Mix']),str(c['Bypass']),str(c['Link']),str(c['Output'])]
                        audio,meta=capture(argv,meta_path,label)
                        require(audio.shape==transport.shape and np.isfinite(audio).all() and meta['rate']==rate and meta['block']==128 and
                            meta['frames']==len(transport) and meta['latency_samples']==0 and meta['timed'] is False and
                            meta['fp_environment']['all_observed_round_to_nearest'] and meta['fp_environment']['observed_caller_fpcr_preserved'],
                            'Actual SDK finite full transport/FP contract differs')
                        return audio,meta
                    original,original_meta=sdk_capture(plan['original_sdk_library']['path'],'original-sdk')
                    guarded=[]
                    for role,library,binaries in roles:
                        sdk,sdk_meta=sdk_capture(library,role.name+'-sdk')
                        normalized=sdk_meta['normalized_controls']
                        require(len(normalized)==8 and np.asarray(normalized,dtype='<f4').tobytes()==
                            np.asarray(original_meta['normalized_controls'],dtype='<f4').tobytes(),'Actual accepted SDK control bytes differ')
                        captures={}
                        metadata={}
                        trace=scratch/(role.name+'.f64')
                        for traced in (0,1):
                            meta_path=scratch/(role.name+'-trace'+str(traced)+'.json')
                            argv=[str(binaries[traced]),str(rate),'128',str(trace) if traced else '-',str(meta_path),
                                *[format(float(np.float32(v)),'.9g') for v in normalized],'110','.00035']
                            captures[traced],metadata[traced]=capture(argv,meta_path,role.name+'-trace'+str(traced))
                            require(captures[traced].shape==transport.shape and np.isfinite(captures[traced]).all(), 'Direct complete finite PCM differs')
                            if rate==44100:
                                g.splice.validate_engine(metadata[traced],traced,SETTINGS,normalized,len(transport))
                            elif rate==48000:
                                old.validate_engine(metadata[traced],traced,SETTINGS,normalized,len(transport))
                            else:
                                validate_supplemental(metadata[traced],traced,normalized,len(transport))
                        observed=dict(role=role.name,trace_pcm_exact=captures[0].tobytes()==captures[1].tobytes(),
                            actual_sdk_pcm_exact=captures[0].tobytes()==sdk.tobytes(),
                            original_sdk_pcm_exact=(sdk.tobytes()==original.tobytes()) if role.name==ROLE_IDS[0] else None,
                            interpretation_blocked=True)
                        case['roles'].append(observed)
                        require(observed['trace_pcm_exact'] and observed['actual_sdk_pcm_exact'] and
                            (role.name!=ROLE_IDS[0] or observed['original_sdk_pcm_exact']), 'Complete TRACE/actual SDK/original baseline guard failed')
                        meta=metadata[1]
                        count=meta['trace_column_count']
                        require(meta['trace_columns']==metadata[0]['trace_columns'] and trace.stat().st_size==len(transport)*count*8,
                            'Detached trace schema differs')
                        guarded.append((role,sdk,meta,trace,observed))
                        del captures,metadata
                    # Both role-specific SDK/TRACE pairs and the API-old-global
                    # original-SDK bridge must pass before any signal metric.
                    case['all_complete_pcm_guards_passed']=True
                    for role,sdk,meta,trace,observed in guarded:
                        count=meta['trace_column_count']
                        data=np.memmap(trace,dtype='=f8',mode='r',shape=(len(transport),count))
                        prefix=None
                        try:
                            index={name:i for i,name in enumerate(meta['trace_columns'])}
                            require(np.array_equal(data[:,index['frame']],np.arange(len(transport))) and
                                np.array_equal(data[:,index['observation_samples']],np.arange(1,len(transport)+1)), 'Full native source clock differs')
                            prefix=data[:len(source)]
                            observed.update(interpretation_blocked=False,metadata=meta,output_sha256=old.decoded_hash(sdk),
                                original_prefix=g.fullband_stems(prefix,index),
                                framing_suffix=g.fullband_stems(data[len(source):],index) if fixture['padding_frames'] else dict(frames=0),
                                wet_adjacent_step=old.distribution(np.max(np.abs(np.diff(prefix[:,[index['wet_l'],index['wet_r']]],axis=0)),axis=1)),
                                scalar_trace_columns=scalar_columns(prefix,index))
                            losses[role.name]=g.levels.eligibility_losses(prefix,index)
                            for width in windows(rate):
                                envelopes[width][role.name]=level_rows(source,prefix,index,width)
                            observed['partial_prefix_supports']={str(width):g.fullband_stems(prefix[-(len(source)%width):],index)
                                if len(source)%width else dict(frames=0) for width in windows(rate)}
                            if fixture['source_kind']=='development-original':
                                observed['trace']=g.splice.aggregate_trace(trace,meta,fixture,plan['references']['44100'])
                                observed['paired_reference']=first.paired_reference_summary(trace,meta,fixture,plan['references']['44100'])
                            elif fixture['source_kind']=='user-original':
                                observed['trace']=old.trace_summary(trace,meta,[],plan['references']['48000'],fixture['id'])
                                observed['paired_reference']=paired48(trace,meta,fixture,plan['references']['48000'],first,old)
                            else:
                                observed['known_signal_observations']=synthetic_summary(prefix,index,fixture,g)
                            if rate==44100:
                                observed['step_context']=g.gain.step_context(prefix,index)
                            if fixture['id']=='identity-am220':
                                wet=np.ascontiguousarray(prefix[:,[index['wet_l'],index['wet_r']]],dtype='<f4')
                                accepted_gain=np.float32(meta['engine_controls']['gain'])
                                expected=np.asarray(transport*accepted_gain,dtype='<f4')
                                observed['identity_guard']=dict(accepted_gain=float(accepted_gain),
                                    wet_original_prefix_pcm_exact=wet.tobytes()==source.tobytes(),
                                    final_complete_pcm_equals_float_input_times_accepted_gain=sdk.tobytes()==expected.tobytes(),
                                    literal_unity_gain_assumed=False)
                                require(observed['identity_guard']['wet_original_prefix_pcm_exact'] and
                                    observed['identity_guard']['final_complete_pcm_equals_float_input_times_accepted_gain'], 'Identity control failed')
                        finally:
                            if prefix is not None:
                                del prefix
                            del data
                        trace.unlink()
                        write_json(out/'result.json',report)
                    case['envelopes']={str(width):aggregate_levels(rows,losses,len(source),width,rate,old) for width,rows in envelopes.items()}
                    case.update(status='complete',interpretation_blocked=False)
                    del guarded,original,source,transport,envelopes
                case['owned_case_workspace_removed']=not scratch.exists()
                write_json(out/'result.json',report)
            require(preflight(args.plan)[:2]==(plan_id,plan),'Reviewed plan changed before final native success')
            report['status']='all14_native_cases_actual_two_sdk_trace_guards_and_unfitted_aggregates_complete'
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error))
        for case in report['cases']:
            if case['status']!='complete':
                case['interpretation_blocked']=True
                for observed in case['roles']:
                    observed['interpretation_blocked']=True
        raise
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM,prior_alarm)
        resource.setrlimit(resource.RLIMIT_CORE,prior_core)
        os.environ.clear()
        os.environ.update(previous_env)
        report.update(owned_workspace_removed=work is not None and not work.exists(),execute_elapsed_seconds=time.monotonic()-started)
        write_json(out/'result.json',report)


def validate_supplemental(meta,traced,normalized,frames):
    require(meta['schema']=='voxshift-dropout42-engine-trace-v1' and meta['rate']==22050 and meta['block']==128 and
        meta['frames']==frames and meta['callbacks']==frames//128 and meta['latency_samples']==0 and meta['timed'] is False and
        meta['trace_enabled'] is bool(traced) and meta['trace_rows']==(frames if traced else 0) and
        meta['trace_dtype']=='native_float64' and meta['trace_byte_order']=='native' and
        len(meta['trace_columns'])==len(set(meta['trace_columns']))==meta['trace_column_count']>0 and
        np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(normalized,dtype='<f4').tobytes() and
        meta['settings_overrides']==dict(minimum_render_pitch_hz=110.,model_gain_time_seconds=.00035) and
        meta['default_installed_settings'] is True, 'Supplemental22050 direct contract differs')
    fp=meta['fp_environment']
    require(fp['caller_controls_preserved'] and fp['callback_controls_stable'] and fp['setup']==fp['preloop']==fp['postloop'] and
        all(fp[key]['available'] and fp[key]['rounding']==0 for key in ('setup','preloop','inside_callback','postloop')), 'Supplemental22050 FP controls differ')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='phase',required=True)
    prepare_parser=commands.add_parser('prepare')
    prepare_parser.add_argument('--output',type=Path,required=True)
    prepare_parser.add_argument('--consumer-source',type=Path,default=DROP/'parabolic47-consumer01/src')
    prepare_parser.add_argument('--consumer-plan',type=Path,default=DROP/'parabolic47-consumer01/PROSPECTIVE_CASES.json')
    prepare_parser.add_argument('--provider-header',type=Path,default=Path('/private/tmp/voxshift-parabolic47-dsp-lab/src/dsp_lab/include/dsp_lab/runtime_parabolic_minimum.hpp'))
    prepare_parser.add_argument('--provider-receipt',type=Path,default=OWN/'parabolic47-provider04/result.json')
    prepare_parser.add_argument('--component-result',type=Path,default=OWN/'parabolic47-component-native01/result.json')
    prepare_parser.add_argument('--zig-python',type=Path,required=True)
    execute_parser=commands.add_parser('execute')
    execute_parser.add_argument('--plan',type=Path,required=True)
    execute_parser.add_argument('--reviewed-plan-sha',required=True)
    execute_parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    require(sys.platform=='darwin' and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            'Use native isolated -I -B tools without optimization')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':
    main()
