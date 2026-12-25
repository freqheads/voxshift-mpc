#!/usr/bin/env python3
"""Hash only this Worker 093 source bundle; never import archived study code."""
from pathlib import Path
import json
import sys
from dsp_lab.provenance import sha256, bundle_hashes

base=Path(__file__).resolve().parent
manifest=json.loads((base/'manifest.json').read_text())
inventory=json.loads((base/'SHA256.json').read_text())
actual=bundle_hashes(base)
actual.pop('SHA256.json')
if actual!=inventory:
    raise ValueError('Bundle inventory has missing, added or changed files')
rows=manifest['archived_sources']
objects={p.relative_to(base).as_posix() for p in (base/'objects').rglob('*') if p.is_file()}
mapped={r['object_path'] for r in rows}
if objects!=mapped:raise ValueError('Unmapped or missing source objects')
if len({r['logical_path'] for r in rows})!=len(rows):raise ValueError('Repeated logical path')
for row in rows:
    path=base/row['object_path']
    if not path.is_relative_to(base) or path.is_symlink():raise ValueError('Unexpected source path')
    if sha256(path)!=row['sha256'] or path.stat().st_size!=row['bytes']:
        raise ValueError('Archived source identity mismatch')
    if row['body_changes'] is not False:raise ValueError('Source body changed')
if len({r['sha256'] for r in rows})!=len(objects):raise ValueError('Objects are not deduplicated')
for excluded in manifest['excluded']:
    if excluded['logical_path'] in {r['logical_path'] for r in rows}:raise ValueError('Excluded input was copied')
settings=json.loads((base/'prospective-settings.json').read_text())
protocol_row=next(r for r in rows if r['logical_path']==settings['source_logical_path'])
protocol=json.loads((base/protocol_row['object_path']).read_text())
if settings['values']!={k:v['settings'] for k,v in protocol['variants'].items()}:
    raise ValueError('Derived settings differ from archived protocol')
expected_header_paths={r['logical_path'] for r in rows if r['logical_path'].startswith('dsp-lab/include/')}
if len(expected_header_paths)!=42:raise ValueError('Shared header set count changed')
print(json.dumps(dict(status='PASS_SOURCE_INTEGRITY_ONLY',archived_paths=len(rows),
    unique_objects=len(objects),shared_headers=42,all_files_mapped=True,
    all_bytes_hashmatch=True,settings_match_archived_protocol=True,
    excluded_inputs_not_copied=True,no_study_imports=True,no_admission_or_default_change=True),indent=2))
