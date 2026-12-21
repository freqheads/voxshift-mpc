"""Link immutable F500 source selection to complete prepared functional artifacts.

This metadata-only finalization preserves the parent seal and exact selected
native binaries, recipes and qualification rules. No plugin load, audio capture
or private-path access occurs. Generated test copies and the separate completed
functional environment are bound before independent public attestation.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT=Path('/private/tmp/voxshift-formant-500')
OUT=ROOT/'evidence/formant-500'
sys.path.insert(0,str(ROOT/'comparison'))
from dsp_lab.provenance import sha256,write_json
from formant200_validation import checked_file
from formant500_capture import attest


def record(path):
    return {'path':str(Path(path).resolve(strict=True)),'sha256':sha256(path)}


def main(args):
    destination=OUT/'finalists-frozen-execution.json'
    if destination.exists():
        raise FileExistsError('Final execution seal already exists')
    core_path=OUT/'finalists-frozen.json'
    if sha256(core_path)!='54339b531b7b494d047cbc73a9e2f6808164df26fc2cd4fbe6c60a9a51507dab':
        raise ValueError('Exact immutable parent source seal required')
    core=json.loads(core_path.read_text())
    prepared_path=checked_file({'path':str(args.prepared),'sha256':args.prepared_sha})
    prepared=json.loads(prepared_path.read_text())
    runtime_path=Path('/private/tmp/voxshift-f500-functional-freeze-v3/functional-runtime-freeze.json')
    if sha256(runtime_path)!='b05943ba108fc2235f0756a2838634f3987bcc01d8fee6f607715620a53ad331':
        raise ValueError('Exact completed V3 functional runtime required')
    helper_path=OUT/'reproduction/agent094/transitive-helper-freeze-v3.json'
    if sha256(helper_path)!='711ca093e0cb49a7a4094898b715ae3e9af5e6c947868f5273ffa7ebfa8b238e':
        raise ValueError('Exact public transitive helper freeze required')
    # The producer supplies a flat, complete execution graph. Each file is
    # checked with the existing public F200 identity helper before publication.
    if (prepared['parent_core_seal']!=record(core_path)
            or prepared['active_runtime_v3']!=record(runtime_path)
            or prepared['native_audio_captures']!=0 or prepared['plugin_loads']!=0
            or prepared['reference_loads']!=0 or prepared['private_access'] is not False):
        raise ValueError('Metadata-only preparation or parent/runtime binding differs')
    flat_record=prepared[args.records_field]
    records=json.loads(checked_file(flat_record).read_text())
    if not isinstance(records,list) or not records:
        raise ValueError('Complete prepared execution record list required')
    additions=[record(prepared_path),flat_record,record(runtime_path),record(helper_path),record(__file__)]
    additions.extend(records)
    for filename in ('functional-runtime-binding-v3.json','functional-dependency-completion-v3.json',
                     'native75-preflight-v3.json','audit_public_freeze_v2.py'):
        additions.append(record(OUT/'reproduction/agent094'/filename))
    additions.extend(record(p) for p in sorted((OUT/'reproduction/agent094').glob('import-smoke-*-v3.json')))
    additions.extend([record(OUT/'agent094-core-freeze-readiness-v2.json'),
                      record(OUT/'agent094-prepared-artifact-readiness.json')])
    unique={}
    for item in [*core['development_amendments'],*additions]:
        path=str(checked_file(item))
        if path in unique and unique[path]['sha256']!=item['sha256']:
            raise ValueError('Conflicting execution identities: '+path)
        unique[path]={'path':path,'sha256':item['sha256']}
    final={**core,
        'created_utc':datetime.now(timezone.utc).isoformat(),
        'parent_core_seal':record(core_path),
        'prepared_functional_artifacts':record(prepared_path),
        'functional_runtime':record(runtime_path),
        'transitive_functional_helpers':record(helper_path),
        'functional_runtime_transition':{
            'previous_immutable_runtime':core['functional_runtime'],
            'completed_separate_runtime':record(runtime_path),
            'reason':'Pillow helper dependency and complete transitive graph added in separate V3 environment before all native functional and fresh captures.',
            'model_source_or_binary_changed':False,
            'previous_environments_preserved':True,
            'source_state':'unpublished exact base+patch+wheel; user requested changes staged'},
        'execution_preparation_policy':'Parent source seal and all original facts preserved; metadata-only prepared graph binds unchanged selected originals and observational build copies. No private input accessed.',
        'development_amendments':list(unique.values())}
    for key in core:
        if key not in ('created_utc','functional_runtime','development_amendments') and final[key]!=core[key]:
            raise ValueError('Parent source/selection/policy identity changed: '+key)
    if [c['candidate_id'] for c in final['candidates']]!=['T045','T040','T077']:
        raise ValueError('Exact frozen finalist order required')
    identities=attest(final)
    write_json(destination,final)
    write_json(OUT/'final-execution-preflight.json',{
        'status':'root_public_only_final_execution_preflight_passed',
        'seal':record(destination),'parent_core_seal':record(core_path),
        'prepared_functional_artifacts':record(prepared_path),
        'attested_files':len(identities),'private_contents_accessed':False,
        'independent094_final_attestation_pending':True,'script':record(__file__)})
    print({'seal':record(destination),'attested_files':len(identities),'private_access':False})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared',type=Path,required=True)
    parser.add_argument('--prepared-sha',required=True)
    parser.add_argument('--records-field',default='flat_complete_records')
    main(parser.parse_args())
