"""Worker41 read-only MPC metadata inventory; prepare is entirely local.

Execution requires a separately issued, live root release bound to this source
and plan. Existing SDK VerifiedRemote owns SSH/run/close. No uploads, remote
files, app/transport/settings changes, audio reads or callback-TID inference.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import time

from dsp_lab.provenance import sha256, toolchain, write_json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PLAN = HERE / 'INVENTORY41_PLAN_V2.json'
PRIOR_PLAN = HERE / 'INVENTORY41_PLAN.json'
HISTORY = HERE / 'inventory41-history/source-only01'
INTERPRETER = '/private/tmp/voxshift-worker41-native-env/bin/python'
HOST = '192.168.1.20'
SDK = Path('/private/tmp/voxshift-latency2/root/sdk-build014/freeze')
ADAPTER = REPO / 'comparison/rolling100_arm_functional.py'
OLD_INVENTORY = REPO / 'research/blocked-pitch/budget36/inventory/inventory-device36.py'
SSH = Path('/usr/bin/ssh')
PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
OWN = Path('/private/tmp/voxshift-worker41-inventory')
SDK_FILES = ('build.py', 'signing.py', 'presets.py', 'mpc_remote.py', 'mpc_discover.py')

UNAME = r'''set -u
printf '%s\n' INVENTORY41_UNAME_BEGIN
if uname -srm; then :; else printf '%s\n' 'UNAVAILABLE:uname'; fi
printf '%s\n' INVENTORY41_UNAME_END
'''
TOPOLOGY = r'''set -u
read_meta() {
  printf 'PATH=%s\n' "$1"
  if test -r "$1"; then
    awk 'NR<=128 {print} NR==129 {print "INCOMPLETE:line_cap128"; exit}' "$1" || printf '%s\n' 'UNAVAILABLE:read_failed'
  else printf '%s\n' UNAVAILABLE; fi
}
printf '%s\n' INVENTORY41_CPU_BEGIN
for name in online possible present; do read_meta "/sys/devices/system/cpu/$name"; done
for id in __CPU_IDS__; do
  test -d "/sys/devices/system/cpu/cpu$id" || continue
  for name in core_id physical_package_id cluster_id thread_siblings_list core_siblings_list; do
    read_meta "/sys/devices/system/cpu/cpu$id/topology/$name"
  done
  read_meta "/sys/devices/system/cpu/cpu$id/cpu_capacity"
  read_meta "/sys/devices/system/cpu/cpu$id/regs/identification/midr_el1"
done
printf '%s\n' 'CPU_ID_CAP=63:compare_online_list_for_incompleteness'
count=0
for directory in /sys/devices/system/cpu/cpufreq/policy[0-9]*; do
  test -d "$directory" || continue
  count=$((count+1))
  if test "$count" -gt 32; then printf '%s\n' INCOMPLETE:policy_cap32; break; fi
  for name in related_cpus affected_cpus scaling_driver scaling_governor scaling_cur_freq cpuinfo_cur_freq cpuinfo_min_freq cpuinfo_max_freq scaling_min_freq scaling_max_freq; do
    read_meta "$directory/$name"
  done
done
printf '%s\n' INVENTORY41_CPU_END
'''.replace('__CPU_IDS__', ' '.join(map(str, range(64))))

SNAPSHOT = r'''set -u
identity_verified=0
collect_mpc() {
  if ! command -v systemctl >/dev/null 2>&1; then printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:no_systemctl'; return; fi
  pid=$(systemctl show acvs --property=MainPID --value 2>/dev/null) || { printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:service_query'; return; }
  case "$pid" in ''|*[!0-9]*) printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:invalid_pid'; return ;; esac
  if test "$pid" -le 1; then printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:not_running'; return; fi
  start=$(awk '{tail=$0; sub(/^.*\) /,"",tail); n=split(tail,f," "); if(n>=20 && f[20]~/^[0-9]+$/)print f[20]; else exit 1}' "/proc/$pid/stat" 2>/dev/null) || { printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:starttime'; return; }
  if ! awk -F: '$NF ~ /(^|\/)acvs\.service$/ {ok=1} END {exit !ok}' "/proc/$pid/cgroup" 2>/dev/null; then printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:cgroup'; return; fi
  executable=$(readlink "/proc/$pid/exe" 2>/dev/null) || { printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:executable'; return; }
  basename=${executable##*/}
  case "$basename" in ''|*[!A-Za-z0-9._+-]*) printf '%s\n' 'MPC_IDENTITY_UNAVAILABLE:unsafe_executable_basename'; return ;; esac
  identity_verified=1
  printf 'MPC_IDENTITY_BEGIN pid=%s starttime=%s executable_basename=%s\n' "$pid" "$start" "$basename"
  # One awk process handles numeric task paths. getline errors are retained;
  # disappearing tasks do not terminate the remaining task inventory.
  {
    count=0
    for task in /proc/$pid/task/[0-9]*; do
      test -d "$task" || continue
      tid=${task##*/}
      case "$tid" in ''|*[!0-9]*) continue ;; esac
      count=$((count+1))
      if test "$count" -gt 512; then printf '%s\n' INCOMPLETE:task_cap512; break; fi
      printf '%s\n' "$task"
    done
  } | awk '
  function inspect(path, kind, line, rc, count, tail, f, n) {
    count=0
    while((rc=(getline line < path))>0) {
      ++count
      if(count>256){print "INCOMPLETE:line_cap256 path=" path; break}
      if(kind=="status" && line~/^(Tgid|Pid|PPid|Threads|Cpus_allowed_list):/) print line
      if(kind=="sched" && line~/^[[:space:]]*(policy|prio)[[:space:]]*:/) print line
      if(kind=="stat") {
        tail=line; sub(/^.*\) /,"",tail); n=split(tail,f," ")
        if(n>=39)printf "starttime_ticks=%s priority=%s nice=%s processor=%s rt_priority=%s policy=%s\n",f[20],f[16],f[17],f[37],f[38],f[39]
        else print "UNAVAILABLE:short_stat"
      }
      if(kind=="schedstat") {
        n=split(line,f," ")
        if(n>=3 && f[1]~/^[0-9]+$/ && f[2]~/^[0-9]+$/ && f[3]~/^[0-9]+$/)
          printf "runtime_ns=%s runqueue_ns=%s timeslices=%s\n",f[1],f[2],f[3]
        else print "UNAVAILABLE:invalid_schedstat"
      }
    }
    if(rc<0 || count==0)print "UNAVAILABLE:task_file path=" path
    close(path)
  }
  /^INCOMPLETE:/ {print;next}
  {n=split($0,p,"/"); tid=p[n]; if(tid!~/^[0-9]+$/){print "UNAVAILABLE:non_numeric_tid";next}
   print "THREAD_BEGIN tid=" tid
   inspect($0 "/status","status");inspect($0 "/stat","stat")
   inspect($0 "/sched","sched");inspect($0 "/schedstat","schedstat")
   print "THREAD_END tid=" tid}
  '
  finalpid=$(systemctl show acvs --property=MainPID --value 2>/dev/null) || finalpid=unavailable
  finalstart=$(awk '{tail=$0; sub(/^.*\) /,"",tail); n=split(tail,f," "); if(n>=20)print f[20];else exit 1}' "/proc/$pid/stat" 2>/dev/null) || finalstart=unavailable
  finalexe=$(readlink "/proc/$pid/exe" 2>/dev/null) || finalexe=unavailable
  if test "$pid" = "$finalpid" && test "$start" = "$finalstart" && test "$executable" = "$finalexe"; then
    printf 'MPC_IDENTITY_STABLE pid=%s starttime=%s executable_basename=%s\n' "$pid" "$start" "$basename"
  else printf '%s\n' MPC_IDENTITY_CHANGED; fi
}
collect_alsa() {
  count=0
  for directory in /proc/asound/card[0-9]*/pcm[0-9]*[pc]/sub[0-9]* /proc/asound/pcm[0-9]*[pc]/sub[0-9]*; do
    test -d "$directory" || continue
    count=$((count+1))
    if test "$count" -gt 64; then printf '%s\n' INCOMPLETE:alsa_substream_cap64; break; fi
    for name in hw_params sw_params status; do
      path=$directory/$name
      printf 'ALSA_PATH=%s\n' "$path"
      if test -r "$path"; then
        awk 'NR<=128 {print} NR==129 {print "INCOMPLETE:alsa_line_cap128";exit}' "$path" || printf '%s\n' UNAVAILABLE:alsa_read
      else printf '%s\n' UNAVAILABLE:alsa_file; fi
    done
  done
  if test "$count" -eq 0; then printf '%s\n' UNAVAILABLE:alsa_substreams; fi
}
recheck_after_alsa() {
  if test "$identity_verified" -ne 1; then printf '%s\n' MPC_FINAL_IDENTITY_UNAVAILABLE; return; fi
  lastpid=$(systemctl show acvs --property=MainPID --value 2>/dev/null) || lastpid=unavailable
  laststart=$(awk '{tail=$0; sub(/^.*\) /,"",tail); n=split(tail,f," "); if(n>=20)print f[20];else exit 1}' "/proc/$pid/stat" 2>/dev/null) || laststart=unavailable
  lastexe=$(readlink "/proc/$pid/exe" 2>/dev/null) || lastexe=unavailable
  if test "$pid" = "$lastpid" && test "$start" = "$laststart" && test "$executable" = "$lastexe"; then
    printf 'MPC_FINAL_IDENTITY_STABLE pid=%s starttime=%s executable_basename=%s\n' "$pid" "$start" "$basename"
  else printf '%s\n' MPC_IDENTITY_CHANGED:after_ALSA; fi
}
printf '%s\n' INVENTORY41_SNAPSHOT_BEGIN
collect_mpc
collect_alsa
recheck_after_alsa
printf '%s\n' 'transport_state=UNVERIFIED' 'callback_tid=UNKNOWN:not_inferred_from_names' 'alsa_period_is_not_plugin_callback_proof=true' INVENTORY41_SNAPSHOT_END
'''


def require(value, message):
    if not value:
        raise ValueError(message)


def ident(path):
    path = Path(path).absolute()
    require(path.is_file() and not path.is_symlink(), 'Bound regular file required: ' + str(path))
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def interpreter_guard():
    require(sys.flags.isolated > 0 and sys.dont_write_bytecode and sys.flags.optimize == 0,
            'Use the bound interpreter with -I -B and without -O before any adapter/Remote use')
    require(sys.executable == INTERPRETER, 'Use the explicitly amended native environment')


def local_dependencies():
    """Import actual adapter, SDK closure and VerifiedRemote CLASS only."""
    interpreter_guard()
    import numpy as np
    spec = importlib.util.spec_from_file_location('inventory41_local_verified_adapter', ADAPTER)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    closure = adapter.sdk_python_dependencies(SDK)
    Base = adapter.remote_class(SDK)
    require(isinstance(Base, type) and Base.__name__ == 'VerifiedRemote', 'Existing verified Remote class required')
    return dict(numpy=dict(version=np.__version__, module=ident(np.__file__)),
                sdk_python_sha256=closure, remote_class=Base.__qualname__,
                Remote_instance_created=False, device_contact=False)


def commands(snapshots):
    require(type(snapshots) is int and snapshots in (1, 2), 'One or two snapshots only')
    rows = [dict(id='uname', script=UNAME, timeout_seconds=8),
            dict(id='cpu-topology-policy', script=TOPOLOGY, timeout_seconds=20),
            dict(id='snapshot-1', script=SNAPSHOT, timeout_seconds=20)]
    if snapshots == 2:
        rows.append(dict(id='snapshot-2', script=SNAPSHOT, timeout_seconds=20, delay_before_seconds=1))
    for row in rows:
        row['sha256'] = hashlib.sha256(row['script'].encode()).hexdigest()
    return rows


def prepare(args):
    interpreter_guard()
    require(not PLAN.exists(), 'Fresh plan only; do not overwrite a reviewed plan')
    require(toolchain().get('source_commit') == PIN and not toolchain().get('editable_install'), 'Published a788 environment required')
    sources = {name: ident(SDK / 'sdk/scripts' / name) for name in SDK_FILES}
    service_source = Path(sources['mpc_remote.py']['path']).read_text()
    require(re.search(r'^MPC_SERVICE\s*=\s*[\"\']acvs[\"\']', service_source, re.M), 'SDK acvs service declaration required')
    dependencies = local_dependencies()
    require(dependencies['sdk_python_sha256'] == {n:r['sha256'] for n,r in sources.items()}, 'Imported SDK differs')
    plan = dict(schema='voxshift-worker41-readonly-inventory-plan-v1', plan_version=2, status='SOURCE_ONLY_NO_DEVICE_CONTACT',
        supersedes=dict(plan=ident(PRIOR_PLAN), source=ident(HISTORY/'inventory41.py')),
        amendment='Explicit pre-execution interpreter/dependency correction: offline native a788+NumPy environment; original source-only plan retained unchanged.',
        host=HOST, service='acvs', snapshots=args.snapshots, snapshot_gap_seconds=1,
        phase_seconds_including_close=120, close_reserve_seconds=5, minimum_remaining_before_contact_seconds=90,
        controller=ident(__file__), prior_inventory=ident(OLD_INVENTORY), remote_adapter=ident(ADAPTER),
        sdk_root=str(SDK), sdk_python_files=sources, ssh_client=ident(SSH),
        interpreter=dict(path=sys.executable, version=sys.version, isolated=True, no_bytecode=True, optimize=0),
        local_import_validation=dependencies, dsp_lab=toolchain(), commands=commands(args.snapshots),
        ssh_policy='Existing VerifiedRemote StrictHostKeyChecking=yes/default known_hosts; public-key only; reject MPC_SSH_BIN; UpdateHostKeys=no',
        allowed_operations=['uname -srm','systemctl show acvs --property=MainPID --value','readlink /proc/verified_PID/exe',
            'awk fixed fields in verified /proc/PID/{stat,cgroup} and /proc/PID/task/numeric_TID/{status,stat,sched,schedstat}',
            'fixed /sys/devices/system/cpu online/possible/present, CPU0..63 topology/capacity/MIDR, <=32 cpufreq policy metadata',
            '<=64 ALSA proc substreams: hw_params,sw_params,status; shell test/case/printf/control and awk getline'],
        exclusions=['No Name/comm output, cmdline, environ, fd, project files, raw memory, stacks, cores, raw audio or /dev/snd opens',
            'No uploads/remote files/spools/probes, app/transport actions, settings/signals, affinity/priority/governor changes',
            'No fallback process scan or callback-TID inference; no ALSA-period==plugin-callback inference'],
        transport_state='UNVERIFIED', project_identity='User selected currently loaded project; project contents/name are not read',
        limits=['Snapshots are explanatory and non-atomic; thread races/missing fields/caps remain unknown/errors.',
            'Only match schedstat rows across snapshots when PID and process/thread starttime identities match.',
            'Remote.run timeout loses partial stdout and cannot prove a stalled remote read/DBus operation has stopped.',
            'SSH/SDK local control socket scratch is removed through existing Remote.close; no remote writes.',
            'No callback/deadline/timing/frequency-causality qualification.'],
        root_release_schema='voxshift-worker41-readonly-inventory-root-release-v1',
        root_release_scope='currently-loaded-project-readonly-inventory-only',
        readiness_policy='Root release binds a source/plan-bound root_readiness_record. The fresh ACK flag validates only ACKs actually received; it does not assert a complete owner quorum. Missing/idle/non-ACK owners must be explicitly represented.',
        root_readiness_record_schema='voxshift-worker41-readonly-inventory-readiness-v1',
        root_readiness_record_fields=['host','scope','plan_sha256','controller_sha256','transport_state',
            'root_approved_readonly_with_reported_statuses','owners','quorum_complete'],
        owner_record_fields=['owner','status','source_reference'],
        owner_status_values=['ACK','NO_ACK','BUSY','UNKNOWN'])
    write_json(PLAN, plan)
    print(PLAN)


def preflight():
    interpreter_guard()
    plan = json.loads(PLAN.read_text())
    require(plan['schema'] == 'voxshift-worker41-readonly-inventory-plan-v1' and plan['host'] == HOST and
            plan['phase_seconds_including_close'] == 120 and plan['transport_state'] == 'UNVERIFIED', 'Exact inventory plan required')
    require(plan['commands'] == commands(plan['snapshots']), 'Fixed read-only allowlist bytes changed')
    require(plan['dsp_lab'] == toolchain() and plan['interpreter']['path'] == sys.executable and
            plan['interpreter']['version'] == sys.version, 'Bound interpreter/published package required')
    for row in [plan['controller'], plan['remote_adapter'], plan['ssh_client'], *plan['sdk_python_files'].values()]:
        require(ident(row['path']) == row, 'Bound source/SSH input changed: ' + row['path'])
    require(local_dependencies() == plan['local_import_validation'], 'Local dependency/class import validation changed')
    require(not os.environ.get('MPC_SSH_BIN'), 'No SSH override allowed')
    return plan


def release(path, plan, initial=False):
    identity = ident(path)
    grant = json.loads(Path(path).read_text())
    require(grant.get('schema') == plan['root_release_schema'] and grant.get('approved') is True and
            grant.get('host') == HOST and grant.get('scope') == plan['root_release_scope'] and
            grant.get('plan_sha256') == sha256(PLAN) and grant.get('controller_sha256') == sha256(__file__) and
            grant.get('fresh_device_coordination_ACKs_valid') is True and grant.get('transport_state') == 'UNVERIFIED',
            'Exact separate root release and fresh device coordination required')
    readiness_id = grant.get('root_readiness_record')
    require(isinstance(readiness_id, dict) and ident(readiness_id.get('path', '')) == readiness_id,
            'Source-bound root readiness record required')
    readiness = json.loads(Path(readiness_id['path']).read_text())
    require(readiness.get('schema') == plan['root_readiness_record_schema'] and readiness.get('host') == HOST and
            readiness.get('scope') == plan['root_release_scope'] and readiness.get('plan_sha256') == sha256(PLAN) and
            readiness.get('controller_sha256') == sha256(__file__) and readiness.get('transport_state') == 'UNVERIFIED' and
            readiness.get('root_approved_readonly_with_reported_statuses') is True,
            'Readiness must bind this exact source/plan and explicit root decision')
    owners = readiness.get('owners')
    require(isinstance(owners, list) and bool(owners) and
            all(isinstance(row, dict) and isinstance(row.get('owner'), str) and row['owner'] and
                row.get('status') in plan['owner_status_values'] and
                isinstance(row.get('source_reference'), str) and bool(row['source_reference']) for row in owners) and
            len({row['owner'] for row in owners}) == len(owners), 'Explicit unique owner statuses/source references required')
    require(type(readiness.get('quorum_complete')) is bool and
            readiness['quorum_complete'] == all(row['status'] == 'ACK' for row in owners),
            'Readiness quorum label must truthfully match recorded statuses; no UI ACK may be inferred')
    for key in ('created_unix','expires_unix','owner_window_started_unix','owner_window_expires_unix'):
        require(type(grant.get(key)) in (int,float) and math.isfinite(grant[key]), 'Finite live release window required')
    start,end = grant['owner_window_started_unix'],grant['owner_window_expires_unix']
    require(start <= grant['created_unix'] < grant['expires_unix'] <= end <= start+120, 'Maximum120-second owner window required')
    now = time.time()
    require(grant['created_unix'] <= now < grant['expires_unix'], 'Root release not live')
    if initial:
        require(min(end,grant['expires_unix'])-now >= 90, 'DEFER: fewer than90 seconds remain; no contact')
    return identity,grant


def run(args):
    plan=preflight();auth_id,grant=release(args.release,plan,initial=True)
    output=args.output.absolute();require(output.is_relative_to(OWN) and output != OWN, 'Owned local output child required')
    output.mkdir(parents=True,exist_ok=False)
    begun=time.monotonic();deadline=min(begun+120,begun+grant['expires_unix']-time.time())
    report=dict(schema='voxshift-worker41-readonly-inventory-result-v1',status='running',plan=ident(PLAN),controller=ident(__file__),
        root_release=auth_id,root_readiness_record=grant['root_readiness_record'],
        readiness_quorum_complete=json.loads(Path(grant['root_readiness_record']['path']).read_text())['quorum_complete'],
        started_unix=time.time(),transport_state='UNVERIFIED',commands=[],
        actual_callback_tid=None,ALSA_period_is_plugin_callback_proof=False,remote_writes=[],device_settings_changed=False)
    remote=None;failure=None
    save=lambda:write_json(output/'summary.json',report)
    save()
    try:
        spec=importlib.util.spec_from_file_location('inventory41_existing_remote_adapter',ADAPTER)
        adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
        require(adapter.sdk_python_dependencies(SDK)=={n:r['sha256'] for n,r in plan['sdk_python_files'].items()}, 'Exact SDK import closure required')
        Base=adapter.remote_class(SDK)
        allowed={'sh -c '+__import__('shlex').quote(row['script']) for row in plan['commands']}
        class ReadOnlyRemote(Base):
            def _command(self, text):
                require(text in allowed, 'Remote command outside exact reviewed allowlist')
                built=super()._command(text)
                return [built[0],'-o','PreferredAuthentications=publickey','-o','PasswordAuthentication=no',
                    '-o','KbdInteractiveAuthentication=no','-o','UpdateHostKeys=no',*built[1:]]
        require(release(args.release,plan,initial=True)==(auth_id,grant), 'Root release changed before contact')
        remote=ReadOnlyRemote(HOST,password=None)
        require(ident(remote.ssh)==plan['ssh_client'] and remote.password is None, 'Pinned key-only SDK SSH required')
        # Local argv construction only. Remote.run below is the first contact.
        built=remote._command(next(iter(allowed)))
        require('StrictHostKeyChecking=yes' in built and not any(x.startswith('UserKnownHostsFile=') for x in built), 'Existing known-host verification required')
        for command in plan['commands']:
            require(preflight()==plan and release(args.release,plan)==(auth_id,grant), 'Reviewed plan/release changed')
            delay=command.get('delay_before_seconds',0)
            require(deadline-time.monotonic()>delay+plan['close_reserve_seconds'], 'Inventory budget exhausted')
            if delay: time.sleep(delay)
            remaining=deadline-time.monotonic()-plan['close_reserve_seconds']
            row=dict(id=command['id'],script_sha256=command['sha256'],started_unix=time.time());report['commands'].append(row);save()
            try:
                rc,stdout,stderr=remote.run(command['script'],timeout=min(command['timeout_seconds'],remaining))
                path=output/(command['id']+'.stdout.txt');path.write_bytes(stdout)
                row.update(returncode=rc,stdout=ident(path),stderr=stderr,ended_unix=time.time())
                text=stdout.decode('utf-8','replace')
                row['unknown_or_incomplete_markers']=sorted(set(re.findall(r'(?:UNAVAILABLE|INCOMPLETE|MPC_IDENTITY_CHANGED)[^\n]*',text)))
                if command['id'].startswith('snapshot-'):
                    ids=re.findall(r'^MPC_FINAL_IDENTITY_STABLE pid=([0-9]+) starttime=([0-9]+) executable_basename=([A-Za-z0-9._+-]+)$',text,re.M)
                    stable=len(ids)==1 and 'MPC_IDENTITY_CHANGED' not in text
                    row['stable_service_identity']=dict(zip(('pid','starttime_ticks','executable_basename'),ids[0])) if stable else None
                save();require(rc==0,'Read-only command failed; no retry')
            except BaseException as error:
                row.update(error_type=type(error).__name__,error=str(error),ended_unix=time.time(),SDK_timeout_partial_stdout_unavailable=True);raise
        identities=[r.get('stable_service_identity') for r in report['commands'] if r['id'].startswith('snapshot-')]
        stable=bool(identities) and all(x is not None and x==identities[0] for x in identities)
        report['same_service_episode_across_snapshots']=stable if len(identities)==2 else None
        report['status']='completed_readonly_metadata' if stable else 'completed_with_unknown_or_changed_service_identity'
    except BaseException as error:
        failure=error;report.update(status='INCOMPLETE_no_retry',error_type=type(error).__name__,error=str(error))
    finally:
        if remote is not None:
            try:
                scratch=remote._tmp;remote.close();report['SDK_Remote_closed']=True
                report['SDK_local_scratch_removed']=scratch is None or not Path(scratch).exists()
            except BaseException as error:
                failure=failure or error;report['close_error']=repr(error)
        report.update(ended_unix=time.time(),elapsed_monotonic_seconds=time.monotonic()-begun,finalized=True)
        report['within120_seconds_including_close']=report['elapsed_monotonic_seconds']<=120
        report['within_owner_window']=report['ended_unix']<=grant['owner_window_expires_unix']
        if failure or not report['within120_seconds_including_close'] or not report['within_owner_window']:report['status']='INCOMPLETE_no_retry'
        save()
    if failure:raise failure
    require(report['within120_seconds_including_close'] and report['within_owner_window'],'Inventory exceeded bound')
    print(output/'summary.json')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='operation',required=True)
    p=sub.add_parser('prepare');p.add_argument('--snapshots',type=int,choices=(1,2),default=2)
    p=sub.add_parser('run');p.add_argument('--release',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    prepare(args) if args.operation=='prepare' else run(args)
