"""Read-only handler metadata/strings through the existing SDK VerifiedRemote."""
from pathlib import Path
import datetime
import hashlib
import importlib.util
import json
import sys

ROOT=Path('/private/tmp/voxshift-cold-stage-diagnostic')
OUT=ROOT/'core-inventory01'
plan=json.loads((ROOT/'plan-device01.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert plan['host']=='192.168.1.20'
assert sha(plan['remote_adapter']['path'])==plan['remote_adapter']['sha256']
assert sha(plan['remote_source']['path'])==plan['remote_source']['sha256']
spec=importlib.util.spec_from_file_location('cold_core_inventory_existing_verified_remote',plan['remote_adapter']['path'])
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
remote=module.remote_class(Path(plan['sdk_snapshot']))(plan['host'])
report={'schema':'voxshift-owned-core-inventory-handler-discovery-v1',
        'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'scope':'Existing SDK VerifiedRemote only; read-only helper metadata/strings. No crash payload/log/audio opened, no settings/install/restart/build/probe/delete action.',
        'transport_adapter':plan['remote_adapter'],'remote_source':plan['remote_source'],'commands':[]}
try:
    for command in [
        'command -v strings stat find date readlink',
        "stat -c 'path=%n dev=%d ino=%i size=%s blocks=%b mtime=%Y ctime=%Z mode=%f uid=%u gid=%g' /usr/bin/az01-coredump",
        'strings /usr/bin/az01-coredump',
    ]:
        code,stdout,stderr=remote.text(command,timeout=30)
        row={'command':command,'returncode':code,'stdout':stdout,'stderr':stderr}
        report['commands'].append(row)
finally:
    remote.close()
    report['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    OUT.mkdir(exist_ok=True)
    (OUT/'handler-discovery01.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
