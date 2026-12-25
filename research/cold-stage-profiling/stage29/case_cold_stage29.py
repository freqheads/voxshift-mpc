"""Stage02 input adapter, rebound to two original20 cases; future plan/run only."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

HERE = Path(__file__).resolve().parent


def selected_input(case_id):
    plan = json.loads((HERE / 'diagnostic-plan-cold-stage29.json').read_text())
    if case_id not in [row['id'] for row in plan['cases']]:
        raise ValueError('Only the two frozen synthetic cases are permitted')
    entry = plan['source_recipe']
    path = HERE / entry['relative_path']
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
        raise ValueError('Frozen original source recipe changed')
    spec = importlib.util.spec_from_file_location('cold_stage29_existing_plugin_recipe', path)
    recipe = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = recipe
    spec.loader.exec_module(recipe)
    original = json.loads((HERE / 'original20-inputs-controls29.json').read_text())['cases']
    if [{k: v for k, v in row.items() if k != 'generated_synthetic_sha256'} for row in original] != recipe.cases():
        raise ValueError('Original20 controls changed')
    case = next(row for row in original if row['id'] == case_id)
    if case != next(row for row in plan['cases'] if row['id'] == case_id):
        raise ValueError('Selected source/controls differ from frozen plan')
    audio = recipe.source(case)
    if hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest() != case['generated_synthetic_sha256']:
        raise ValueError('Full original frozen source changed')
    return audio[:plan['frames']], case
