"""Shallow file metadata in known cwd/temp fallback roots; no contents."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,sys
ROOT=Path('/private/tmp/voxshift-cold-stage-diagnostic');OUT=ROOT/'core-inventory01'
p=json.loads((ROOT/'plan-device01.json').read_text());sha=lambda q:hashlib.sha256(Path(q).read_bytes()).hexdigest()
assert p['host']=='192.168.1.20' and sha(p['remote_adapter']['path'])==p['remote_adapter']['sha256'] and sha(p['remote_source']['path'])==p['remote_source']['sha256']
s=importlib.util.spec_from_file_location('cold_core_inventory_existing_verified_remote03',p['remote_adapter']['path']);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);r=m.remote_class(Path(p['sdk_snapshot']))(p['host'])
fmt="path=%n dev=%d ino=%i size=%s blocks=%b mtime=%Y ctime=%Z mode=%f uid=%u gid=%g type=%F"
commands=[
    "date -u '+%s %Y-%m-%dT%H:%M:%SZ'",
    "stat -c '"+fmt+"' /data /root /tmp /var/tmp /usr/lib/az01-coredump",
    "find /root /tmp /var/tmp -maxdepth 1 -type f -name 'probe*' -exec stat -c '"+fmt+"' {} +",
    "find /root /tmp /var/tmp -maxdepth 1 -type f -name 'core*' -exec stat -c '"+fmt+"' {} +",
]
report={'schema':'voxshift-owned-core-inventory-shallow-fallback-metadata-v1','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Only clock/config directory metadata and shallow regular probe*/core* file stats in known SSH cwd/temp roots. No file payload, metadata-file body, unrelated logs/audio, process/probe execution or mutation.','commands':[]}
try:
    for command in commands:
        code,out,err=r.text(command,timeout=30);report['commands'].append({'command':command,'returncode':code,'stdout':out,'stderr':err})
finally:
    r.close();report['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(OUT/'fallback-metadata03.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
