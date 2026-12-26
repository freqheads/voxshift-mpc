#!/bin/sh
# VoxShift worker36 exact-owned process policy. SSH remains SDK-owned.
set -eu
umask 077
mode=$1
directory=$2
shift 2
case "$directory" in /tmp/voxshift-worker36.*) ;; *) exit 120 ;; esac
suffix=${directory#/tmp/voxshift-worker36.}
case "$suffix" in ''|*[!A-Za-z0-9]*) exit 120 ;; esac
test "${#suffix}" -ge 6
test -d "$directory"
pidfile="$directory/process.pid"
case "$mode" in
  launch)
    # Only the frozen correctness command or a six-second component run.
    case "$#" in
      2) test "$1" = "$directory/worker36"; test "$2" = --check ;;
      3)
        test "$1" = "$directory/worker36"
        case "$2" in --sync|--async) ;; *) exit 121 ;; esac
        test "$3" = 6
        ;;
      *) exit 121 ;;
    esac
    # Identical PID/starttime publication and late-launch cancellation ordering
    # to practical35. No process name, process group, or broad kill is used.
    start=$(awk '{print $22}' "/proc/$$/stat")
    set -C
    printf '%s %s\n' "$$" "$start" > "$pidfile"
    test ! -e "$directory/cancel" || exit 125
    # SDK Remote.run discards partial stdout on timeout. Keep available JSONL
    # here until the adapter has stopped the owned process and retrieved it.
    exec > "$directory/stdout.jsonl"
    exec 2> "$directory/stderr.log"
    exec "$@"
    ;;
  stop)
    test "$#" -eq 1
    expected_wrapper_hash=$1
    case "$expected_wrapper_hash" in ''|*[!a-f0-9]*) exit 122 ;; esac
    test "${#expected_wrapper_hash}" -eq 64
    : > "$directory/cancel"
    if test ! -s "$pidfile"; then
      printf '%s\n' 'cancelled_before_published_pid'
      exit 0
    fi
    read -r pid start < "$pidfile"
    case "$pid" in ''|*[!0-9]*) exit 122 ;; esac
    case "$start" in ''|*[!0-9]*) exit 122 ;; esac
    same_process() {
      test -r "/proc/$pid/stat" || return 1
      current=$(awk '{print $22}' "/proc/$pid/stat")
      test "$current" = "$start"
    }
    owned_process() {
      same_process || return 1
      executable=$(readlink "/proc/$pid/exe") || return 1
      test "$executable" = "$directory/worker36" && return 0
      command_hash=$(sha256sum "/proc/$pid/cmdline") || return 1
      command_hash=${command_hash%% *}
      test "$command_hash" = "$expected_wrapper_hash"
    }
    if ! same_process; then
      printf '%s\n' 'published_process_gone_or_pid_reused'
      exit 0
    fi
    owned_process || { printf '%s\n' 'refused_unverified_pid_path' >&2; exit 123; }
    kill -TERM "$pid" 2>/dev/null || true
    count=0
    while same_process && test "$count" -lt 20; do
      owned_process || exit 123
      sleep .1
      count=$((count + 1))
    done
    if same_process; then
      owned_process || exit 123
      kill -KILL "$pid" 2>/dev/null || true
      count=0
      while same_process && test "$count" -lt 20; do
        owned_process || exit 123
        sleep .1
        count=$((count + 1))
      done
    fi
    same_process && { printf '%s\n' 'owned_process_still_present' >&2; exit 124; }
    printf '%s\n' 'exact_pid_starttime_path_terminated'
    ;;
  *) exit 126 ;;
esac
