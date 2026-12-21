#!/usr/bin/env python3
"""Run the source-only energy recipe, then publish compact numbered evidence.

The first recipe's completed reports are retained before compaction. Reuse the
existing ABI probe through an include, avoiding a 12 KB duplicate source.
"""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / 'evidence/parameter-100'
B = Path('/private/tmp/voxshift-p100-models/C010-r3-energy')
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100_native as native
import parameter100_pulse_observer as observer
from dsp_lab.provenance import sha256, write_json


def refresh(value):
    if isinstance(value, list):
        return [refresh(v) for v in value]
    if isinstance(value, dict):
        value = {k: refresh(v) for k, v in value.items()}
        if 'path' in value and 'sha256' in value:
            path = Path(value['path'])
            if path.parent == E and path.name.startswith('agent021'):
                value['sha256'] = sha256(path)
        return value
    return value


def save(name, value):
    (E / name).write_text(json.dumps(value, separators=(',', ':'), ensure_ascii=False) + '\n')


def main():
    if '--compact-existing' not in sys.argv:
        try:
            runpy.run_path(str(E / 'agent021_build_energy.py'), run_name='__main__')
        except RuntimeError as error:
            if not str(error).startswith('Numbered evidence exceeds compact budget:'):
                raise
    native.runtime()
    archive = B / 'evidence-initial'
    if archive.exists():
        raise FileExistsError(archive)
    archive.mkdir()
    originals = [p for p in sorted(E.glob('agent021*')) if p.suffix in ('.json', '.cpp')]
    records = []
    for path in originals:
        destination = archive / path.name
        shutil.copy2(path, destination)
        assert sha256(path) == sha256(destination)
        records.append(native.record(destination))
    write_json(archive / 'inventory.json', {'originals': records,
               'initial_recipe_budget_failure_bytes': 113852,
               'scope': 'Completed build/source/ABI evidence before compact publication; no audio or host execution.'})
    probe = E / 'agent021-abi-probe.cpp'
    included = E / 'agent023-abi-probe.cpp'
    assert probe.read_bytes() == included.read_bytes()
    probe.write_text('#include "' + str(included) + '"\n')
    layout = json.loads((E / 'agent021-abi-layout.json').read_text())
    argv = layout['compile_argv']
    binary = B / 'agent021-abi-probe-compact'
    if binary.exists():
        raise FileExistsError(binary)
    argv[argv.index('-o') + 1] = str(binary)
    result = subprocess.run(argv, capture_output=True, text=True, check=False)
    (E / 'agent021-abi-compile.log').write_text(result.stdout + result.stderr)
    result.check_returncode()
    actual = json.loads(subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout)
    observer.validate_layout(actual)
    assert all(actual[key] == layout[key] for key in actual)
    layout['source_records'][0] = native.record(probe)
    layout['source_records'].append(native.record(included))
    layout['probe_binary'] = native.record(binary)
    layout['probe_reuse'] = 'Unchanged existing layout-only probe included verbatim; recompilation gives identical full native ABI layout.'
    save('agent021-abi-layout.json', layout)
    for name in ('agent021-build.json', 'agent021-exportoff-build.json',
                 'agent021-analytic-calibration.json', 'agent021-source-checks.json',
                 'agent021-prospective-plan.json', 'agent021-report.json'):
        value = refresh(json.loads((E / name).read_text()))
        if name == 'agent021-report.json':
            value['reproduction'] = native.record(__file__)
            value['initial_evidence_preserved'] = native.record(archive / 'inventory.json')
            value['compact_publication'] = 'Initial recipe completed all builds/proofs then raised only the 113852-byte evidence-budget guard. Compact JSON and a verbatim existing-probe include reduce publication size; initial evidence retained.'
        save(name, value)
    total = sum(p.stat().st_size for p in E.glob('agent021*') if p.is_file())
    assert total < 100000, total
    print(json.dumps({'status': 'complete_no_host_or_audio', 'numbered_artifact_bytes': total,
                      'report': native.record(E / 'agent021-report.json'),
                      'plan': native.record(E / 'agent021-prospective-plan.json')}))


if __name__ == '__main__':
    main()
