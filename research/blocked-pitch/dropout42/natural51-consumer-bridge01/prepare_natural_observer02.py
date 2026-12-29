"""Source-only natural243 observer bridge and final contract/identity record."""
from pathlib import Path
import difflib
import json

from dsp_lab.provenance import sha256, toolchain, write_json


REPO = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
STUDY = REPO / 'research/blocked-pitch/dropout42'
PLAN01_SHA = '352881831cb1894f4c64f6476f355e3281d388aba58a06039f252a971df33005'
OBSERVER51_SHA = '576a1daa92cc7b0e86e60acd62966ec5c60bbdb9af0c70ef0c2498a86295a093'
OBSERVER197_SHA = 'ee55c41a5649d7097cf4bb72378106e755166fa1cfdb49f510f14b1f23219f17'
REPLACEMENTS = (
    ('        request.enabled=arm!=0 && frame>=11025 && frame<220500;\n',
     '        request.enabled=false;\n'),
    ('        request.targetHz=arm==2?110.:(arm==3&&frame>=66167&&frame<132323?110.:220.);\n',
     '        request.targetHz=0.;\n'),
    ('        const int arm=std::stoi(argv[15]);require(arm>=0&&arm<=3,"Only off/220/110/script arms planned");\n',
     '        const int arm=std::stoi(argv[15]);require(arm==0,"Natural51 forbids synthetic guidance");\n'),
    ('        meta<<"{\\"schema\\":\\"voxshift-dropout42-engine-trace-v1\\",\\"rate\\":"<<rate<<",\\"block\\":"<<Block\n',
     '        meta<<"{\\"schema\\":\\"voxshift-dropout42-engine-trace-v1\\",\\"rate\\":"<<rate<<",\\"block\\":"<<Block\n'
     '            <<",\\"natural51_readonly\\":true,\\"synthetic_guidance_allowed\\":false"\n'),
)


def identity(path):
    return dict(path=str(path.relative_to(REPO)), sha256=sha256(path), bytes=path.stat().st_size)


def fields(source):
    return [line for line in source.splitlines() if line.startswith(' X("')]


def main():
    target = HERE / 'observer/natural51.cpp'
    out = HERE / 'source-plan02.json'
    if target.exists() or out.exists():
        raise FileExistsError('Fresh final observer and source-plan02 required')
    previous = HERE / 'source-plan.json'
    if sha256(previous) != PLAN01_SHA:
        raise ValueError('Original source bridge plan changed')
    plan = json.loads(previous.read_text())
    # Verify all retained draft artifacts and the already-created exact engines.
    for key in ('generator', 'contract', 'original_handoff48', 'natural_baseline', 'unchanged_request_off_observer'):
        item = plan[key]
        if sha256(REPO / item['path']) != item['sha256']:
            raise ValueError('Retained draft source changed: ' + key)
    for name, variant in plan['variants'].items():
        for key in ('source', 'engine', 'tracker', 'patch'):
            item = variant[key]
            if sha256(REPO / item['path']) != item['sha256']:
                raise ValueError('Frozen variant artifact changed: ' + name + '/' + key)
    source = STUDY / 'source-clock51-observer01/observer51.cpp'
    natural197 = STUDY / 'natural-chronology50-observer01/observer50.cpp'
    if sha256(source) != OBSERVER51_SHA or sha256(natural197) != OBSERVER197_SHA:
        raise ValueError('Frozen observer input changed')
    original = source.read_text()
    derivative = original
    for old, new in REPLACEMENTS:
        if derivative.count(old) != 1:
            raise ValueError('Expected exactly one natural-observer edit site: ' + old)
        derivative = derivative.replace(old, new, 1)
    original_fields = fields(original)
    natural_fields = fields(derivative)
    baseline_fields = fields(natural197.read_text())
    if len(original_fields) != 243 or natural_fields != original_fields:
        raise ValueError('All243 observer field lines must remain literal and ordered')
    if len(baseline_fields) != 197 or natural_fields[:196] != baseline_fields[:196]:
        raise ValueError('Original196 common field expressions/order must remain literal')
    restored = derivative
    for old, new in reversed(REPLACEMENTS):
        if restored.count(new) != 1:
            raise ValueError('Natural-observer reversal is ambiguous')
        restored = restored.replace(new, old, 1)
    if restored != original:
        raise ValueError('Observer must differ solely by four declared text substitutions')
    target.parent.mkdir()
    target.write_text(derivative)
    patch = HERE / 'natural243-observer02.patch'
    patch.write_text(''.join(difflib.unified_diff(
        original.splitlines(keepends=True), derivative.splitlines(keepends=True),
        fromfile=str(source.relative_to(REPO)), tofile=str(target.relative_to(REPO)))))
    contract = HERE / 'CONTRACT02.md'
    write_json(out, dict(
        schema='voxshift-natural51-old-global-source-bridge-v2',
        status='source_only_not_preprocessed_compiled_rendered_or_executed',
        supersedes=dict(source_plan=identity(previous),
                        scope='Five roles retained; natural243 derivative replaces draft natural197 observer proposal'),
        generator=identity(Path(__file__)), contract=identity(contract), tools=toolchain(),
        original_handoff48=plan['original_handoff48'], natural_baseline=plan['natural_baseline'],
        natural_baseline_exact_same_two_line_removal=True,
        variants=plan['variants'], selector=plan['selector'],
        removed_literal_lines=plan['removed_literal_lines'],
        future_compile_roles=plan['future_compile_roles'], future_role_flags_only=True,
        observer=dict(source=identity(source), natural243=identity(target), patch=identity(patch),
                      historical_natural197=identity(natural197), columns=243,
                      all243_field_lines_literal_ordered=True, common196_literal_ordered=True,
                      appended_n50_output_gain=False, hard_request_enabled=False,
                      inert_request_target_hz=0, runtime_arm_must_equal=0,
                      metadata_natural51_readonly=True, metadata_synthetic_guidance_allowed=False,
                      edits=[dict(old=old, new=new) for old, new in REPLACEMENTS],
                      runtime_disabled_and_natural_publication_guards_required=True),
        publication_retention='Existing243 rows at full_range_updated from reset through first body model entry plus entry and predecessor; original common fields only, no new curve observer',
        runtime_or_listening_result=False, audio_read_render_compile_device_action=False,
        production_default_or_preview_changed=False))
    print(str(out.relative_to(REPO)), sha256(out))
    print(str(target.relative_to(REPO)), sha256(target))


if __name__ == '__main__':
    main()
