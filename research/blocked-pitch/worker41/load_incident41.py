"""VoxShift loading-incident metadata only; no install, restart or audio access.

Uses the existing verified MPC SDK transport and DSP Lab provenance. The
allowlisted command emits service/resource fields and filtered numeric crash
events, never raw kernel messages, process memory, cores or project contents.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import shlex
import sys
import time

from dsp_lab.provenance import sha256, toolchain, write_json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
SDK = Path('/private/tmp/voxshift-latency2/root/sdk-build014/freeze')
ADAPTER = REPO / 'comparison/rolling100_arm_functional.py'
PREVIOUS = HERE / 'INVENTORY41_PLAN_V2.json'

SCRIPT = r'''set -u
printf '%s\n' INCIDENT41_METADATA_BEGIN
date -u '+UTC=%Y-%m-%dT%H:%M:%SZ'
awk '{print "UPTIME_SECONDS=" $1}' /proc/uptime
awk '/^btime / {print "BOOT_UNIX=" $2}' /proc/stat
awk '/^(MemTotal|MemAvailable|MemFree|SwapTotal|SwapFree|CommitLimit|Committed_AS):/ {print}' /proc/meminfo
systemctl show acvs -p ActiveState -p SubState -p MainPID -p NRestarts -p Result -p ExecMainCode -p ExecMainStatus -p ExecMainStartTimestampMonotonic -p ExecMainExitTimestampMonotonic || printf '%s\n' SERVICE_METADATA_UNAVAILABLE
pid=$(systemctl show acvs -p MainPID --value)
case "$pid" in ''|0|*[!0-9]*) printf '%s\n' CURRENT_MPC_PID_UNAVAILABLE;; *)
  if test -r "/proc/$pid/status"; then
    printf 'STATUS_PID=%s\n' "$pid"
    awk '/^(Name|State|Tgid|Pid|PPid|Threads|VmPeak|VmSize|VmRSS|VmData|VmStk|VmSwap|Cpus_allowed_list):/ {print}' "/proc/$pid/status"
    awk '/^Max (stack size|address space|processes|open files)/ {print}' "/proc/$pid/limits"
  else printf '%s\n' CURRENT_MPC_STATUS_UNAVAILABLE; fi;;
esac
for library in '/nvme/VST2 Plugins/FreqHeads - VST - VoxShift/VST/voxshift-arm32.so' '/nvme/VST2 Plugins/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'; do
  if test -r "$library"; then sha256sum "$library"; else printf '%s\n' INSTALLED_LIBRARY_UNAVAILABLE; fi
done
if command -v dmesg >/dev/null 2>&1; then
  { if dmesg; then printf '%s\n' INCIDENT41_DMESG_RC0; else printf '%s\n' INCIDENT41_DMESG_FAILED; fi; } | awk '
    {lines++}
    /comm="MPC([^"]*)?"/ && /sig=[0-9]/ {
      pid="UNKNOWN"; sig="UNKNOWN"; stamp="UNKNOWN";
      for(i=1;i<=NF;i++) {
        if($i ~ /^pid=[0-9]+$/) pid=substr($i,5);
        if($i ~ /^sig=[0-9]+$/) sig=substr($i,5);
      }
      if(match($0,/\[[ ]*[0-9]+\.[0-9]+\]/)) {
        stamp=substr($0,RSTART,RLENGTH); gsub(/[\[\] ]/,"",stamp);
      }
      events++; if(events<=32) print "MPC_SIGNAL_EVENT uptime=" stamp " pid=" pid " sig=" sig;
    }
    /Out of memory|oom-kill|invoked oom-killer|Killed process/ {oom++; if(index($0,"MPC")) mpcoom++}
    /^INCIDENT41_DMESG_RC0$/ {ok=1}
    /^INCIDENT41_DMESG_FAILED$/ {failed=1}
    END {
      print "KERNEL_RING_LINES_SEEN=" lines;
      print "MPC_SIGNAL_EVENTS_IN_AVAILABLE_RING=" events+0;
      print "OOM_RELATED_LINES_IN_AVAILABLE_RING=" oom+0;
      print "MPC_OOM_RELATED_LINES_IN_AVAILABLE_RING=" mpcoom+0;
      print "DMESG_SUCCESS=" ok+0;
      print "DMESG_FAILED=" failed+0;
      if(events>32) print "INCOMPLETE_SIGNAL_EVENT_CAP32=1";
    }'
else printf '%s\n' DMESG_UNAVAILABLE; fi
if command -v journalctl >/dev/null 2>&1; then
  { if journalctl -u acvs --since '-30 min' -n 120 -o short-monotonic --no-pager; then
      printf '%s\n' INCIDENT41_JOURNAL_RC0
    else printf '%s\n' INCIDENT41_JOURNAL_FAILED; fi; } | awk '
    /Main process exited/ {
      stamp="UNKNOWN";
      if(match($0,/\[[ ]*[0-9]+\.[0-9]+\]/)) {
        stamp=substr($0,RSTART,RLENGTH); gsub(/[\[\] ]/,"",stamp);
      }
      if(index($0,"status=11/SEGV")) print "MPC_SERVICE_EXIT uptime=" stamp " signal=11";
      else if(index($0,"status=6/ABRT")) print "MPC_SERVICE_EXIT uptime=" stamp " signal=6";
      else if(index($0,"status=9/KILL")) print "MPC_SERVICE_EXIT uptime=" stamp " signal=9";
      else print "MPC_SERVICE_EXIT uptime=" stamp " signal=UNCLASSIFIED";
    }
    /^INCIDENT41_JOURNAL_RC0$/ {ok=1}
    /^INCIDENT41_JOURNAL_FAILED$/ {failed=1}
    END {print "JOURNAL_SUCCESS=" ok+0; print "JOURNAL_FAILED=" failed+0}'
else printf '%s\n' JOURNAL_UNAVAILABLE; fi
printf '%s\n' INCIDENT41_METADATA_END
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError('Use isolated -I -B interpreter without -O')
    if os.environ.get('MPC_SSH_BIN'):
        raise ValueError('SSH executable override is not permitted')
    installed = toolchain()
    if installed.get('source_commit') != PIN or installed.get('editable_install'):
        raise ValueError('Use bound published a788 environment')
    old = json.loads(PREVIOUS.read_text())
    for entry in old['sdk_python_files'].values():
        if sha256(entry['path']) != entry['sha256']:
            raise ValueError('Prior verified SDK support changed')
    if sha256(ADAPTER) != old['remote_adapter']['sha256']:
        raise ValueError('Prior verified SDK adapter changed')
    output = args.output.resolve()
    if not output.is_relative_to(REPO/'evidence/blocked-pitch/worker41'):
        raise ValueError('Use incident evidence child')
    output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='voxshift-load-incident41-readonly-v1',
        status='PREPARED_NO_DEVICE_CONTACT', started_unix=time.time(),
        controller_sha256=sha256(__file__), previous_plan_sha256=sha256(PREVIOUS),
        adapter_sha256=sha256(ADAPTER), sdk_python_files=old['sdk_python_files'],
        command_sha256=hashlib.sha256(SCRIPT.encode()).hexdigest(),
        command=SCRIPT, dsp_lab=installed, no_remote_writes=True,
        no_install_restart_transport_or_scheduling=True, no_audio_core_or_memory_reads=True,
        actual_loaded_ABI=None, fault_cause=None, diagnostic_phase_limit_seconds=180,
        scope='Current loading crash metadata only; ring absence is not proof of no crash/OOM')
    remote = None
    write_json(output/'result.json', report)
    if not args.run:
        return
    begun = time.monotonic()
    try:
        spec = importlib.util.spec_from_file_location('incident41_verified_adapter', ADAPTER)
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        if adapter.sdk_python_dependencies(SDK) != {k:v['sha256'] for k,v in old['sdk_python_files'].items()}:
            raise ValueError('Imported SDK closure changed')
        Base = adapter.remote_class(SDK)
        allowed = 'sh -c ' + shlex.quote(SCRIPT)
        class ReadOnlyRemote(Base):
            def _command(self, text):
                if text != allowed:
                    raise ValueError('Command outside incident metadata allowlist')
                built = super()._command(text)
                return [built[0], '-o', 'PreferredAuthentications=publickey', '-o',
                    'PasswordAuthentication=no', '-o', 'KbdInteractiveAuthentication=no',
                    '-o', 'UpdateHostKeys=no', *built[1:]]
        remote = ReadOnlyRemote('192.168.1.20', password=None)
        if Path(remote.ssh) != Path('/usr/bin/ssh') or remote.password is not None:
            raise ValueError('Pinned existing key-only SDK SSH required')
        built = remote._command(allowed)
        if 'StrictHostKeyChecking=yes' not in built:
            raise ValueError('Existing known-host verification required')
        rc, stdout, stderr = remote.run(SCRIPT, timeout=30)
        (output/'metadata.txt').write_bytes(stdout)
        report.update(returncode=rc, stdout_sha256=sha256(output/'metadata.txt'), stderr=stderr,
            status='READONLY_METADATA_COMPLETE' if rc == 0 else 'INCOMPLETE_NO_RETRY')
    except BaseException as error:
        report.update(status='INCOMPLETE_NO_RETRY', error=repr(error))
        raise
    finally:
        if remote is not None:
            scratch = remote._tmp
            remote.close()
            report['SDK_closed'] = True
            report['SDK_local_scratch_removed'] = scratch is None or not Path(scratch).exists()
        report.update(ended_unix=time.time(), elapsed_monotonic_seconds=time.monotonic()-begun)
        write_json(output/'result.json', report)


if __name__ == '__main__':
    main()
