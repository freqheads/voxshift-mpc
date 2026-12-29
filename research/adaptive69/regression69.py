"""Source-only compatibility checks for VoxShift's adaptive68 metric extension.

Fabricated consumer observations exercise old defaults, complete-sidecar
validation and the optional publication callback. No processor, audio file,
compiler, host or device runs here; this is not DSP fidelity evidence.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import io
import json
import sys

import numpy as np
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'evidence/adaptive68/baseline-plan01/consumer-snapshots'
CURRENT = ROOT / 'research/adaptive68/metrics68.py'
SCHEMA = ROOT / 'research/adaptive68/sidecar-schema.json'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class MemorySidecar:
    """Only the text-path protocol consumed by the plugin's metric helper."""
    def __init__(self, rows):
        self.text = ''.join(json.dumps(row, allow_nan=False) + '\n' for row in rows)

    def open(self):
        return io.StringIO(self.text)


def require(value, message):
    if not value:
        raise ValueError(message)


def fabricated_trace(columns, kind):
    frames = 4096
    trace = np.zeros((frames, len(columns)), dtype='<f8')
    ix = {name: i for i, name in enumerate(columns)}
    def put(name, value):
        trace[:, ix[name]] = value
    n = np.arange(frames)
    put('frame', n)
    put('h56_clock', n + 1)
    put('h56_reset_epoch', 1)
    truth = np.where(n < 3072, 220., 0.)
    available = (n >= 64) & (n < 3072)
    hz = np.full(frames, 220.)
    if kind == 'null':
        available[:] = False
        hz[:] = 0.
        truth[:] = 0.
    elif kind == 'steps':
        hz[1024:2048] = 440.
        hz[2048:3072] = 55.
        available[2300:2400] = False
    put('full_range_ready', n >= 32)
    for name in ('full_range_voiced', 'selection_voiced', 'provisional_available',
                 'confirmed_available', 'selected_available', 'pitch_voiced',
                 'model_valid', 'render_eligible', 'render_active'):
        put(name, available)
    for name in ('full_range_hz', 'selection_hz', 'provisional_hz',
                 'confirmed_hz', 'selected_hz', 'source_hz'):
        put(name, hz)
    for name in ('full_range_confidence', 'selection_confidence'):
        put(name, .95)
    put('full_range_rms', .2)
    put('stable_yin_estimates', available.astype(float) * 2.)
    put('voiced_weight', available.astype(float))
    put('pitch_source', available.astype(float) * 2.)
    put('local_updated', n % 32 == 0)
    put('full_range_updated', np.isin(n, [128, 256, 384]))
    for name in ('dry_l', 'dry_r', 'periodic_l', 'periodic_r',
                 'wet_l', 'wet_r', 'output_l', 'output_r'):
        put(name, np.where(available, .1, 0.))
    recipe = dict(events=[dict(frame=0, kind='cold_onset', after_hz=220.),
                          dict(frame=3072, kind='zero_tail', after_hz=0.)])
    return trace, truth, recipe


def fabricated_sidecar(trace, columns, schema):
    ix = {name: i for i, name in enumerate(columns)}
    curves = [[None, 1., .0001, .2, .3, .6],
              [None, 1., None, .05, .1, .2],
              [None, 1., .0002, .3, .4, .7]]
    rows = []
    totals = dict(publication_records=3, all_trough_records=0,
                  eligible_trough_records=0, normalized_curve_queries=18,
                  nonfinite_curve_values=0, minimum_lag=2, maximum_lag=4,
                  analysis_clock_discontinuities=1,
                  pending_analysis_clock_discontinuities=0)
    for ordinal, (frame, curve) in enumerate(zip([128, 256, 384], curves)):
        finite = all(value is not None for value in curve[2:5])
        minimum = min(curve[2:5]) if finite else None
        def value(name):
            return float(trace[frame, ix[name]])
        row = {name: None for name in schema['top_level_fields']}
        row.update(schema=schema['record_schema'], frame=frame,
                   engine_clock_after_tick=value('h56_clock'), engine_reset_epoch=1.,
                   epoch_changed_since_last_publication=ordinal == 0,
                   analysis_clock_discontinuity_since_previous_publication=ordinal == 2,
                   analysis_clock_discontinuities_since_previous_publication=int(ordinal == 2),
                   analysis_clock_discontinuities_total=int(ordinal == 2),
                   pre_tick_source_hz=value('source_hz'), post_tick_source_hz=value('source_hz'),
                   analysis_reference_channel=0, analysis_reference_switches=0,
                   previous_publication=dict(frame=128) if ordinal == 1 else None,
                   last_confirmed_publication=None,
                   raw=dict(ready=True, rms=.2),
                   selection=dict(selected_hz=value('selected_hz'),
                                  confirmed_available=bool(value('confirmed_available')),
                                  stable_estimates=value('stable_yin_estimates')),
                   policy=dict(silence_rms=1.e-5, integer_confidence_minimum=.9,
                               near_global_absolute_gap=.01),
                   minimum_lag=2, maximum_lag=4, curve_first_lag=0, curve_last_lag=5,
                   curve=curve, curve_complete=True,
                   nonfinite_curve_values=sum(v is None for v in curve),
                   nonfinite_search_values=sum(v is None for v in curve[2:5]),
                   observed_search_minimum=minimum,
                   selected_lag_reconstruction_matches=True,
                   eligible_count_reconstruction_matches=True)
        troughs = []
        vals = np.array([float('nan') if v is None else v for v in curve])
        for lag in range(2, 5):
            a, b, c = vals[lag-1:lag+2]
            left, right = bool(lag == 2 or b <= a), bool(lag == 4 or b < c)
            if not (left and right):
                continue
            confidence = bool(np.isfinite(b) and not 1. - b < .9)
            near = bool(finite and not b > minimum + .01)
            outer = bool(finite and not 1. - minimum < .9)
            troughs.append(dict(lag=lag, a=curve[lag-1], b=curve[lag], c=curve[lag+1],
                                integer_confidence=1. - b,
                                raw_global_gap=b - minimum if finite else None,
                                left_boundary_or_nonincreasing=left,
                                right_boundary_or_strict_increasing=right,
                                integer_confidence_pass=confidence,
                                near_global_gap_pass=near, original_outer_pass=outer,
                                original_eligible=bool(confidence and near and outer),
                                actual_selected=bool(confidence and near and outer)))
        row.update(troughs=troughs, trough_count=len(troughs),
                   eligible_trough_count=sum(t['original_eligible'] for t in troughs))
        totals['all_trough_records'] += row['trough_count']
        totals['eligible_trough_records'] += row['eligible_trough_count']
        totals['nonfinite_curve_values'] += row['nonfinite_curve_values']
        rows.append(row)
    return rows, totals


def run(output):
    require(not output.exists(), 'Fresh regression receipt required')
    load(OLD / 'fixtures68.py', 'fixtures68')
    old = load(OLD / 'metrics68.py', 'adaptive69_old_metrics_regression')
    current = load(CURRENT, 'adaptive69_new_metrics_regression')
    columns = json.loads((ROOT/'evidence/adaptive68/baseline-plan01/plan.json').read_text())['columns']
    schema = json.loads(SCHEMA.read_text())
    checks = []
    def check(value, label):
        checks.append(dict(label=label, passed=bool(value)))
        require(value, label)
    for kind in ('positive', 'null', 'steps'):
        trace, truth, recipe = fabricated_trace(columns, kind)
        check(old.summarize(trace, columns, truth, recipe) == current.summarize(trace, columns, truth, recipe),
              kind + ': summarize default deep equality')
        explicit = dict(recipe, rate=44100, body_frames=52920)
        check(current.summarize(trace, columns, truth, explicit) == old.summarize(trace, columns, truth, recipe),
              kind + ': explicit old rate/body equality')
    trace, truth, _ = fabricated_trace(columns, 'positive')
    rows, metadata = fabricated_sidecar(trace, columns, schema)
    quality = dict(diagnostic_wrong_frames=[128], diagnostic_withdrawal_frames=[256, 350])
    def summarize(module, data, observer=None):
        args = (MemorySidecar(data), metadata, trace, columns, truth, quality, schema)
        return module.trough_summary(*args) if observer is None else module.trough_summary(*args, publication_observer=observer)
    reference = summarize(old, rows)
    check(reference == summarize(current, rows), 'complete sidecar default deep equality')
    seen = []
    def observe(row, curve):
        before = copy.deepcopy(row)
        writable_rejected = False
        try:
            curve[0] = 0.
        except ValueError:
            writable_rejected = True
        require(writable_rejected and not curve.flags.writeable, 'Publication curve must be read-only')
        seen.append(dict(frame=row['frame'], curve_values=len(curve), curve_read_only=True,
                         row_unchanged=row == before))
    check(reference == summarize(current, rows, observe), 'optional callback preserves complete returned metric')
    check([r['frame'] for r in seen] == [128, 256, 384] and all(r['row_unchanged'] for r in seen),
          'callback sees each publication once without row mutation')
    malformed = []
    for label, mutate in (
        ('missing_publication', lambda r: r.pop()),
        ('curve_geometry', lambda r: r[0].update(curve_complete=False)),
        ('integer_predicate', lambda r: r[0]['troughs'][0].update(near_global_gap_pass=False)),
        ('previous_publication_chain', lambda r: r[1].update(previous_publication=dict(frame=1))),
        ('discontinuous_history', lambda r: r[2].update(previous_publication=dict(frame=256))),
    ):
        changed = copy.deepcopy(rows)
        mutate(changed)
        errors = []
        for module in (old, current):
            try:
                summarize(module, changed)
            except ValueError as error:
                errors.append(dict(type=type(error).__name__, message=str(error)))
        check(len(errors) == 2 and errors[0] == errors[1], label + ': unchanged rejection semantics')
        malformed.append(dict(case=label, errors=errors))
    record = dict(schema='voxshift-adaptive69-default-metrics-regression-v2',
                  old_source=dict(path=str(OLD/'metrics68.py'), sha256=sha256(OLD/'metrics68.py')),
                  new_source=dict(path=str(CURRENT), sha256=sha256(CURRENT)),
                  recipe=dict(path=str(Path(__file__).resolve()), sha256=sha256(__file__)),
                  fixture_source=dict(path=str(OLD/'fixtures68.py'), sha256=sha256(OLD/'fixtures68.py')),
                  observer_schema_sha256=sha256(SCHEMA), checks=checks,
                  callback_publications=seen, malformed_sidecars=malformed,
                  all_checks_passed=all(c['passed'] for c in checks),
                  actual_engine_executed=False, compiler=False, host=False, audio=False,
                  private_audio=False, device=False,
                  scope='Fabricated consumer observations only; no DSP preservation or pitch-quality claim.')
    write_json(output, record)
    print(json.dumps(dict(path=str(output), sha256=sha256(output), checks=len(checks))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output.resolve())
