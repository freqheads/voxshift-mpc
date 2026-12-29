"""Prepare exact two-line old-global bridges; no execution of consumer code."""
from pathlib import Path
import difflib

from dsp_lab.provenance import sha256, toolchain, write_json


REPO = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
STUDY = REPO / 'research/blocked-pitch/dropout42'
ENGINE = 'LowLatencyVoiceEngine.h'
TRACKER = 'AdaptiveVoiceTracker.h'
OPT_IN = (
    b'            // Explicit synchronous-only research opt-in; Hybrid still rejects this enum.\n'
    b'            adaptive.yinSelection=VoiceYinSelection::earliestNearRefinedGlobalMinimum;\n'
)
FROZEN = {
    'handoff48': ('handoff48-consumer01',
                  '0955f56604c5afb5525164445c98a4d3773c6c900c8225e3f7d903613f197a1f'),
    'natural50': ('natural-chronology50-consumer01',
                  'bcf60804fc809bf2ac9ed65a8f8839f19140815a756b397ae3ef5de2b9e571e7'),
    'capture50': ('capture50-consumer01',
                  'fd29e0e2abd4283fe6ced6727bb4b62427ac40b038197d71da45b4bc5f64c81f'),
    'source51': ('source-clock51-consumer01',
                 '3a44f5c2f31a4b2fb76e678a8e12e7cac196a7532ec00f98e55340edfdac4ae9'),
}
TRACKER_SHA = '244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
OBSERVER_SHA = 'ee55c41a5649d7097cf4bb72378106e755166fa1cfdb49f510f14b1f23219f17'


def identity(path):
    return dict(path=str(path.relative_to(REPO)), sha256=sha256(path), bytes=path.stat().st_size)


def main():
    plan = HERE / 'source-plan.json'
    if plan.exists() or any((HERE / name).exists() for name in ('capture50', 'source51')):
        raise FileExistsError('Fresh bridge outputs required; retained sources must not be overwritten')
    files = {name: STUDY / directory / 'src' / ENGINE
             for name, (directory, _) in FROZEN.items()}
    for name, (_, digest) in FROZEN.items():
        if sha256(files[name]) != digest:
            raise ValueError('Frozen engine changed: ' + name)
    original = {name: path.read_bytes() for name, path in files.items()}
    if original['handoff48'].count(OPT_IN) != 1:
        raise ValueError('Exactly one original selector opt-in required')
    if original['handoff48'].replace(OPT_IN, b'', 1) != original['natural50']:
        raise ValueError('Natural50 must be precisely the declared two-line removal')
    tracker = STUDY / FROZEN['natural50'][0] / 'src' / TRACKER
    if sha256(tracker) != TRACKER_SHA:
        raise ValueError('Frozen natural tracker changed')
    observer = STUDY / 'natural-chronology50-observer01/observer50.cpp'
    if sha256(observer) != OBSERVER_SHA:
        raise ValueError('Existing request-off natural197 observer changed')
    artifacts = {}
    for name in ('capture50', 'source51'):
        if original[name].count(OPT_IN) != 1:
            raise ValueError('Exactly one inherited selector opt-in required: ' + name)
        derivative = original[name].replace(OPT_IN, b'', 1)
        if b'adaptive.yinSelection=' in derivative:
            raise ValueError('Unexpected remaining selector override: ' + name)
        expected = original[name].splitlines(keepends=True)
        actual = derivative.splitlines(keepends=True)
        delta = list(difflib.unified_diff(
            [line.decode() for line in expected], [line.decode() for line in actual],
            fromfile=str(files[name].relative_to(REPO)),
            tofile=str((HERE / name / 'src' / ENGINE).relative_to(REPO))))
        removed = [line[1:].encode() for line in delta
                   if line.startswith('-') and not line.startswith('---')]
        added = [line for line in delta if line.startswith('+') and not line.startswith('+++')]
        if b''.join(removed) != OPT_IN or added:
            raise ValueError('Unexpected source edits: ' + name)
        if b'#define VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 0\n' not in derivative:
            raise ValueError('Capture50 must remain disabled by default')
        if name == 'source51' and b'#define VOXSHIFT_TEST_SOURCE_CLOCK51 0\n' not in derivative:
            raise ValueError('Source51 must remain disabled by default')
        variant = HERE / name / 'src'
        variant.mkdir(parents=True)
        engine = variant / ENGINE
        engine.write_bytes(derivative)
        (variant / TRACKER).write_bytes(tracker.read_bytes())
        patch = HERE / (name + '-old-global.patch')
        patch.write_text(''.join(delta))
        if sha256(variant / TRACKER) != TRACKER_SHA:
            raise ValueError('Tracker copy differs')
        artifacts[name] = dict(
            source=identity(files[name]), engine=identity(engine),
            tracker=identity(variant / TRACKER), patch=identity(patch),
            removed_lines=2, added_lines=0,
            reversible_exact_removal=True,
            inherited_feature_default_zero=True)
    write_json(plan, dict(
        schema='voxshift-natural51-old-global-source-bridge-v1',
        status='source_only_not_preprocessed_compiled_rendered_or_executed',
        generator=identity(Path(__file__)), contract=identity(HERE / 'CONTRACT.md'),
        tools=toolchain(),
        original_handoff48=identity(files['handoff48']),
        natural_baseline=identity(files['natural50']),
        natural_baseline_exact_same_two_line_removal=True,
        unchanged_request_off_observer=identity(observer), observer_columns=197,
        selector='earliestNearGlobalMinimum via unchanged AdaptiveVoiceSettings default',
        removed_literal_lines=OPT_IN.decode().splitlines(), variants=artifacts,
        future_compile_roles={
            'natural-baseline': dict(engine='natural50', capture50=0, source51=0),
            'capture50-disabled': dict(engine='capture50', capture50=0, source51=0),
            'capture50-enabled': dict(engine='capture50', capture50=1, source51=0),
            'source51-disabled': dict(engine='source51', capture50=1, source51=0),
            'source51-enabled': dict(engine='source51', capture50=1, source51=1)},
        future_role_flags_only=True,
        observer_publication_retention='Existing197 rows where full_range_updated==1 from reset through first body model entry, preserving frame and source clocks; no curve observer added',
        numerical_or_listening_result=False,
        production_default_or_preview_changed=False,
        audio_read_render_compile_device_action=False))
    print(str(plan.relative_to(REPO)), sha256(plan))


if __name__ == '__main__':
    main()
