#!/bin/sh
# Run one command in its own process and record around it what ../circuits/measure.sh records: the system's swap
# counters (in pages), the free and inactive pages, the swap in use, the one-minute load average, and the process's
# peak resident set and peak memory footprint as /usr/bin/time reports them. It also records the free disk space,
# because macOS grows its swap files into free disk space, and stops the command if the free space falls below
# MIN_FREE_KB (default 2.5 GB), so that a run that needs more swap than the disk can hold ends as a recorded
# failure and not as a full disk.
#
# Usage: measure.sh <label> <command> [argument ...]
# The command's standard output is copied through. One run at a time: start nothing else heavy beside it.
# SAMPLES=<file> also writes one line a second: seconds since the start, free disk in kB, swap in use, and the
# resident set of the command in kB.
set -u
label=${1:?a label for the run}
shift
[ "$#" -gt 0 ] || { echo "measure.sh: no command" >&2; exit 2; }
export LEANVM_NUM_THREADS=${LEANVM_NUM_THREADS:-4}
min_free_kb=${MIN_FREE_KB:-2621440}
volume=${SWAP_VOLUME:-/System/Volumes/Data}
[ -d "$volume" ] || volume=/
swap_counts() {
    if command -v vm_stat >/dev/null 2>&1; then
        vm_stat | awk '/^Swapins:|^Swapouts:/{gsub(/\./,"",$2); printf "%s%s",sep,$2; sep=","}'
    elif [ -r /proc/vmstat ]; then
        awk '/^pswpin |^pswpout /{printf "%s%s",sep,$2; sep=","}' /proc/vmstat
    else
        printf '%s' '-1,-1'
    fi
}
free_kb() { df -k "$volume" | awk 'NR==2{print $4}'; }
memory_state() {
    if command -v vm_stat >/dev/null 2>&1; then
        vm_stat | awk '/^Pages free:/{gsub(/\./,"",$3); f=$3} /^Pages inactive:/{gsub(/\./,"",$3); i=$3} END{printf "free_pages=%s inactive_pages=%s", f, i}'
        printf ' swap_used=%s load_1min=%s' "$(sysctl -n vm.swapusage | awk '{print $6}')" "$(sysctl -n vm.loadavg | awk '{print $2}')"
    fi
    printf ' disk_free_kb=%s' "$(free_kb)"
}
stderr=$(mktemp)
trap 'rm -f "$stderr"' EXIT
printf 'HOST page_bytes=%s threads=%s date=%s min_free_kb=%s\n' "$(getconf PAGESIZE)" "$LEANVM_NUM_THREADS" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$min_free_kb"
printf 'START label=%s date=%s swap_pages=%s %s\n' "$label" "$(date -u +%H:%M:%S)" "$(swap_counts)" "$(memory_state)"
/usr/bin/time -l "$@" 2>"$stderr" &
timer=$!
(
    lowest=$(free_kb)
    began=$(date +%s)
    while kill -0 "$timer" 2>/dev/null; do
        now=$(free_kb)
        if [ -n "${SAMPLES:-}" ]; then
            child=$(pgrep -P "$timer" | head -n 1)
            printf '%s %s %s %s\n' "$(( $(date +%s) - began ))" "$now" "$(sysctl -n vm.swapusage | awk '{print $6}')" \
                "$([ -n "$child" ] && ps -o rss= -p "$child" | tr -d ' ')" >> "$SAMPLES"
        fi
        [ "$now" -lt "$lowest" ] && lowest=$now
        if [ "$now" -lt "$min_free_kb" ]; then
            printf 'WATCHDOG label=%s free disk %s kB is below %s kB: stopping the run\n' "$label" "$now" "$min_free_kb"
            pkill -TERM -P "$timer"
            sleep 2
            pkill -KILL -P "$timer"
            break
        fi
        sleep 1
    done
    printf 'DISK label=%s lowest_free_kb=%s\n' "$label" "$lowest"
) &
watch=$!
status=0
wait "$timer" || status=$?
wait "$watch" 2>/dev/null
# The command's own standard error (the tests print their tables on standard output; panics go here).
grep -v -E '^ +[0-9]+ +(maximum resident|average |page |swaps|block |messages |signals |voluntary|involuntary|instructions|cycles|peak memory)|real .*user .*sys' "$stderr" | sed 's/^/STDERR /'
awk '/ real /{t=$1} /maximum resident set size/{r=$1} /peak memory footprint/{p=$1} END{printf "TIME real_s=%s max_rss=%s peak_footprint=%s\n", t, r, p}' "$stderr"
[ "$status" -eq 0 ] || printf 'FAILED label=%s status=%s\n' "$label" "$status"
printf 'END label=%s date=%s swap_pages=%s %s\n' "$label" "$(date -u +%H:%M:%S)" "$(swap_counts)" "$(memory_state)"
exit "$status"
