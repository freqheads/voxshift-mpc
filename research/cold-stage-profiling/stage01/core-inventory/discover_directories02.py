"""Read-only crash-directory and probe-named file metadata; no payload reads."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,sys
ROOT=Path('/private/tmp/voxshift-cold-stage-diagnostic');OUT=ROOT/'core-inventory01'
p=json.loads((ROOT/'plan-device01.json').read_text())
sha=lambda q:hashlib.sha256(Path(q).read_bytes()).hexdigest()
assert p['host']=='192.168.1.20' and sha(p['remote_adapter']['path'])==p['remote_adapter']['sha256'] and sha(p['remote_source']['path'])==p['remote_source']['sha256']
s=importlib.util.spec_from_file_location('cold_core_inventory_existing_verified_remote02',p['remote_adapter']['path']);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
r=m.remote_class(Path(p['sdk_snapshot']))(p['host'])
fmt="path=%n dev=%d ino=%i size=%s blocks=%b mtime=%Y ctime=%Z mode=%f uid=%u gid=%g type=%F"
commands=[
    "stat -c '"+fmt+"' /data/coredumps /data/coredumps.enabled /usr/lib/az01-coredump/choose-dump-directory",
    'readlink -f /data/coredumps',
    'strings /usr/lib/az01-coredump/choose-dump-directory',
    "find /data/coredumps -maxdepth 1 -type f -name 'probe*' -exec stat -c '"+fmt+"' {} +",
]
report={'schema':'voxshift-owned-core-inventory-directory-discovery-v1','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-only handler configuration strings and probe-prefixed pathname/stat metadata only. No dump, unrelated log/metadata or audio content opened; no mutations.','commands':[]}
try:
    for command in commands:
        code,out,err=r.text(command,timeout=30);report['commands'].append({'command':command,'returncode':code,'stdout':out,'stderr':err})
finally:
    r.close();report['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(OUT/'directory-discovery02.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
