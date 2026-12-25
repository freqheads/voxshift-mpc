"""Source-only adapter. Calling selected_input later generates the frozen original diagnostic."""
from pathlib import Path
import hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent

def selected_input():
    plan=json.loads((HERE/'diagnostic-plan-cold-stage02.json').read_text());entry=plan['source_recipe'];path=Path(entry['path'])
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Frozen source recipe changed')
    spec=importlib.util.spec_from_file_location('cold_stage02_existing_plugin_recipe',path)
    recipe=importlib.util.module_from_spec(spec);sys.modules[spec.name]=recipe;spec.loader.exec_module(recipe)
    original=json.loads((HERE/'original20-inputs-controls-cold-stage02.json').read_text())['cases']
    if [{k:v for k,v in row.items() if k!='generated_synthetic_sha256'} for row in original]!=recipe.cases():raise ValueError('Original20 controls changed')
    case=next(row for row in original if row['id']==plan['case']['id']);audio=recipe.source(case)
    if hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest()!=case['generated_synthetic_sha256']:raise ValueError('Full frozen source changed')
    return audio[:plan['frames']],case
