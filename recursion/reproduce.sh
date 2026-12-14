#!/bin/sh
# Rebuild everything in this folder from clean clones, and rerun it. Nothing is written outside the work directory
# given as the first argument (default: a new directory below ${TMPDIR:-/tmp}) and, with LOGS set, that directory.
#
#   sh reproduce.sh [work directory]
#
# What it does, in order. Steps 1 to 6 are light (under 1 GB of memory each). Step 7 is heavy.
#
#   1. Clones leanPCS at 0539959 and fetches leanVM at 9d50c92a3, the commit leanPCS's Keccak VM route is built on.
#   2. Patches leanVM with leanPCS's own trace writer (crates/leanvm/univariate/src/prover/dump_keccak/apply.sh),
#      adds src/leanvm/pool-trace to it, and builds leanVM's command line and pool-trace.
#   3. Adds src/leanpcs/pool_recursion.rs to leanPCS's tests and builds it with leanPCS's own two recursion tests.
#   4. Regenerates the leanVM programs from their generators and compares them with the ones kept in src/leanvm.
#   5. Runs every program on every test case (src/fixtures): the program, a reference written with another
#      Keccak-256 library, and the dedicated circuit's recorded verdict must agree. Then gives the programs bad
#      advice on accepted cases, which they must refuse, removes one check at a time to see whether those tests
#      notice (mutation_check.py), and runs leanVM's own prover on the programs.
#   6. Writes the traces (leanPCS's 128-signature benchmark, the pool statements, the hash chains) and runs the
#      first proof and the check of the second proof's circuit on each pool statement and hash chain.
#   7. With HEAVY=1: leanPCS's own end-to-end test on its committed 128-signature proof, then the whole route on
#      the pool statements. Each needs about 11 GB of memory. Read "Measurements" in README.md first.
#      On a machine short of memory the system grows its swap files into the free disk space, and gives the space
#      back only slowly. So before each heavy run the script waits until WAIT_FREE_KB of disk are free (default
#      5400000, about 5.1 GiB), for at most WAIT_S seconds (default 1800), and skips the run if they never are.
#      SKIP_LIGHT=1 skips steps 5 and 6, and SKIP_LEANPCS_TEST=1 skips leanPCS's own test.
#
# FIXTURES=1 also rebuilds the test cases from the dedicated circuits of ../circuits and compares them with the
# ones kept in src/fixtures (it clones leanPCS a second time and applies ../leanpcs-setup and ../circuits to it).
#
# LEANPCS_SOURCE and LEANVM_SOURCE may name local Git mirrors. LOGS names the directory for the logs (default
# <work directory>/logs: the logs kept in ./logs are not touched). CASES lists the heavy cases (default
# "privacy-pools-32-32 railgun-2x2-16 railgun-1x2-16"; "leanvm-128-signatures" is leanPCS's benchmark statement
# from its trace), TRIALS the fixtures of each (default "1").
# ALLOCATOR is passed to the provers' allocator as _RJEM_MALLOC_CONF (default: freed memory is returned to the
# system at once, without which the second proof did not fit a 16 GB laptop; ALLOCATOR=default keeps leanPCS's
# own setting, which keeps freed memory).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=${1:-$(mktemp -d "${TMPDIR:-/tmp}/recursion.XXXXXXXX")}
mkdir -p "$work"
work=$(cd "$work" && pwd)
logs=${LOGS:-$work/logs}
mkdir -p "$logs"
leanpcs_pin=053995903ac65b735b85cfc891de23bec009efa4
leanvm_pin=9d50c92a34aabb4df6b0c4502f056e1f07b26bab
export RUSTFLAGS="${RUSTFLAGS:--C target-cpu=native}"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-4}"
unset CARGO_TARGET_DIR
case "${ALLOCATOR:-return}" in
    default) ;;
    return) export _RJEM_MALLOC_CONF="dirty_decay_ms:0,muzzy_decay_ms:0" ;;
    *) export _RJEM_MALLOC_CONF="$ALLOCATOR" ;;
esac
say() { printf '== %s\n' "$*" >&2; }

say "1. leanPCS $leanpcs_pin and leanVM $leanvm_pin in $work"
lab=$work/leanpcs
if [ ! -d "$lab" ]; then
    git clone -q --no-checkout "${LEANPCS_SOURCE:-https://github.com/leanEthereum/leanPCS.git}" "$lab"
    git -C "$lab" checkout -q --detach "$leanpcs_pin"
fi
vm=$work/leanvm-9d50c92a3
if [ ! -d "$vm" ]; then
    git init -q "$work/leanvm.git"
    git -C "$work/leanvm.git" fetch -q --depth 1 "${LEANVM_SOURCE:-https://github.com/leanEthereum/leanMultisig}" "$leanvm_pin"
    mkdir -p "$vm"
    git -C "$work/leanvm.git" archive "$leanvm_pin" | tar -x -C "$vm"
    sh "$lab/crates/leanvm/univariate/src/prover/dump_keccak/apply.sh" "$vm" >/dev/null
fi

say "2. Building leanVM and pool-trace"
rm -rf "$vm/bins/pool-trace"
cp -R "$here/src/leanvm/pool-trace" "$vm/bins/pool-trace"
# pool-trace is a new member of leanVM's workspace, so its lock file gains one entry: no --locked here.
(cd "$vm" && cargo build --release -p leanvm-cli -p pool-trace) >"$logs/build-leanvm.log" 2>&1
pool_trace=$vm/target/release/pool-trace

say "3. Building leanPCS's recursion tests and pool_recursion"
cp "$here/src/leanpcs/pool_recursion.rs" "$lab/crates/leanvm/rec/tests/pool_recursion.rs"
(cd "$lab" && cargo test --release --locked -p leanvm_rec --test pipeline --test pi2_real --test pool_recursion --no-run) \
    >"$logs/build-leanpcs.log" 2>&1
binary() { ls -t "$lab"/target/release/deps/"$1"-* | grep -v '\.d$' | head -n 1; }
pi2_real=$(binary pi2_real)
pool_recursion=$(binary pool_recursion)

if [ -n "${FIXTURES:-}" ]; then
    say "   The test cases, from the dedicated circuits of ../circuits"
    tree=$work/circuits-tree
    if [ ! -d "$tree" ]; then
        git clone -q --no-checkout "${LEANPCS_SOURCE:-https://github.com/leanEthereum/leanPCS.git}" "$tree"
        git -C "$tree" checkout -q --detach "$leanpcs_pin"
        git -C "$tree" apply "$here/../leanpcs-setup/leanpcs.patch"
        cp -R "$here/../leanpcs-setup/overlay/." "$tree"
        git -C "$tree" apply "$here/../circuits/pools.patch"
        cp -R "$here/../circuits/overlay/." "$tree"
    fi
    mkdir -p "$tree/crates/membership/quotient/examples"
    cp "$here/src/fixtures/pool_fixtures.rs" "$tree/crates/membership/quotient/examples/"
    (cd "$tree" && cargo build --release --locked -p quotient --example pool_fixtures) >"$logs/build-fixtures.log" 2>&1
    for set in privacy-pools privacy-pools-full railgun railgun-full; do
        case "$set" in *-full) file=$set ;; *) file=$set-small ;; esac
        "$tree/target/release/examples/pool_fixtures" "$set" | diff -q - "$here/src/fixtures/$file.txt" >&2
    done
    say "   The test cases are the ones kept in src/fixtures"
fi

say "4. The programs, from their generators"
programs=$work/programs
mkdir -p "$programs"
for depth in 2 5 32; do
    python3 -B "$here/src/leanvm/gen_privacy_pools.py" "$depth" "$depth" >"$programs/privacy_pools_${depth}_${depth}.py"
done
for shape in "1 2 4" "2 2 4" "2 2 2" "1 2 16" "2 2 16"; do
    # shellcheck disable=SC2086
    set -- $shape
    python3 -B "$here/src/leanvm/gen_railgun.py" "$1" "$2" "$3" >"$programs/railgun_$1_$2_$3.py"
done
diff -r "$programs" "$here/src/leanvm/programs" >&2
say "   The programs are the ones kept in src/leanvm/programs"

if [ -z "${SKIP_LIGHT:-}" ]; then
say "5. Every program on every test case"
for set in privacy-pools-small privacy-pools-full railgun-small railgun-full; do
    "$pool_trace" check "$programs" "$here/src/fixtures/$set.txt" >"$logs/check-$set.txt"
    tail -n 1 "$logs/check-$set.txt" >&2
done
# Bad advice (bits that are not bits, wrong inverses, cells out of range) on accepted cases: all refused.
(
    for case in "privacy-pools-full d32/fixture-1" "privacy-pools-small d5/honest-11-10-2-0" \
        "railgun-full 2x2-d16/fixture-1" "railgun-full 1x2-d16/fixture-1"; do
        # shellcheck disable=SC2086
        set -- $case
        "$pool_trace" hints "$programs" "$here/src/fixtures/$1.txt" "$2"
    done
) >"$logs/check-bad-advice.txt"
grep '^SUMMARY' "$logs/check-bad-advice.txt" >&2
# One check removed from the programs at a time: do the two tests above notice?
python3 -B "$here/mutation_check.py" "$pool_trace" >"$logs/mutation.txt"
tail -n 1 "$logs/mutation.txt" >&2
# leanVM's own prover and verifier on the three programs: another proof system, which no contract here verifies.
(
    for case in "privacy-pools-full d32/fixture-1" "railgun-full 2x2-d16/fixture-1" "railgun-full 1x2-d16/fixture-1"; do
        # shellcheck disable=SC2086
        set -- $case
        sh "$here/measure.sh" "native:$2" "$pool_trace" native "$programs" "$here/src/fixtures/$1.txt" "$2"
    done
) >"$logs/leanvm-native.txt" 2>&1

fi

traces=$work/traces
mkdir -p "$traces"
# leanPCS's benchmark statement: leanVM's aggregate of 128 signatures, as leanPCS's bench.sh writes its trace.
xmss_trace() {
    if [ ! -f "$traces/xmss128/meta.txt" ]; then
        (cd "$vm" && LEANVM_TRACE_DUMP="$traces/xmss128" ./target/release/leanvm aggregate --xmss 128 --log-inv-rate 1) \
            >"$logs/trace-xmss128.log" 2>&1
    fi
    printf '%s\n' "$traces/xmss128"
}
# The value `y` of a case in a fixtures file.
y_of() { awk -v name="$2" '$1 == "case" { on = ($2 == name) } on && $1 == "y" { print $2; exit }' "$here/src/fixtures/$1.txt"; }
# The trace of a pool case: <kind> <fixtures set> <case prefix> <fixture number>.
trace_of() {
    dir=$traces/$1-fixture-$4
    [ -f "$dir/meta.txt" ] ||
        LEANVM_TRACE_DUMP="$dir" "$pool_trace" dump "$programs" "$here/src/fixtures/$2.txt" "$3/fixture-$4" 2>>"$logs/traces.log"
    printf '%s\n' "$dir"
}
# One measured run of pool_recursion: <label> <mode> <trace> <expected public input or nothing> <log name>.
run() {
    (
        cd "$lab/crates/leanvm/rec"
        export LEANVM_TRACE="$3" POOL_MODE="$2"
        [ -z "$4" ] || export POOL_PUBLIC="$4"
        SAMPLES="$logs/$5.samples.txt" sh "$here/measure.sh" "$1" "$pool_recursion" --ignored --nocapture --exact pool_recursion
    ) >"$logs/$5.txt" 2>&1 || echo "   $1 did not complete: see $logs/$5.txt" >&2
    grep -E '^(RESULT|WATCHDOG|FAILED)' "$logs/$5.txt" | cut -c1-200 >&2 || true
}
pool_case() { # <name> -> kind, fixtures set, case prefix
    case "$1" in
        privacy-pools-32-32) echo "privacy-pools-32-32 privacy-pools-full d32" ;;
        railgun-2x2-16) echo "railgun-2x2-16 railgun-full 2x2-d16" ;;
        railgun-1x2-16) echo "railgun-1x2-16 railgun-full 1x2-d16" ;;
        *) echo "unknown case $1" >&2; exit 1 ;;
    esac
}
if [ -z "${SKIP_LIGHT:-}" ]; then
    say "6. The traces, then the first proof and the second proof's circuit on each (light)"
    xmss_trace >/dev/null
    [ ! -f "$logs/trace-xmss128.log" ] || grep 'trace dumped' "$logs/trace-xmss128.log" | cut -c1-200 >&2 || true
    for name in privacy-pools-32-32 railgun-2x2-16 railgun-1x2-16; do
        # shellcheck disable=SC2046
        set -- $(pool_case "$name")
        dir=$(trace_of "$1" "$2" "$3" 1)
        run "$name:fixture1:circuit" circuit "$dir" "$(y_of "$2" "$3/fixture-1")" "$name.fixture1.circuit"
    done
    for n in 65 71 512 4096; do
        dir=$traces/synthetic-$n
        [ -f "$dir/meta.txt" ] || LEANVM_TRACE_DUMP="$dir" "$pool_trace" synthetic "$n" 2>>"$logs/traces.log"
        run "synthetic:$n:circuit" circuit "$dir" "" "synthetic-$n.circuit"
    done
    # leanPCS's own test of its contract's gas at 128 and 400 signatures, for the same figures at its two shapes.
    (cd "$lab/crates/leanvm/rec" && sh "$here/measure.sh" leanpcs:real_gas "$pi2_real" --ignored --nocapture --exact real_gas) \
        >"$logs/leanpcs-real_gas.txt" 2>&1 || echo "   leanPCS's real_gas did not complete: see $logs/leanpcs-real_gas.txt" >&2
fi

# Wait until enough disk is free for the swap a heavy run causes. Fails if it never is.
enough_disk() {
    want=${WAIT_FREE_KB:-5400000}
    waited=0
    volume=${SWAP_VOLUME:-/System/Volumes/Data}
    [ -d "$volume" ] || volume=/
    while [ "$(df -k "$volume" | awk 'NR==2{print $4}')" -lt "$want" ]; do
        [ "$waited" -lt "${WAIT_S:-1800}" ] || return 1
        sleep 20
        waited=$((waited + 20))
    done
}
if [ -n "${HEAVY:-}" ]; then
    if [ -z "${SKIP_LEANPCS_TEST:-}" ]; then
        say "7. Heavy: leanPCS's own end-to-end test on its 128-signature proof"
        if enough_disk; then
            (
                cd "$lab/crates/leanvm/rec"
                PI2_VECTOR=keccak128_rec4 SAMPLES="$logs/leanpcs-real_end_to_end-128.samples.txt" sh "$here/measure.sh" \
                    leanpcs:real_end_to_end:128 "$pi2_real" --ignored --nocapture --exact real_end_to_end
            ) >"$logs/leanpcs-real_end_to_end-128.txt" 2>&1 || echo "   it did not complete: see $logs/leanpcs-real_end_to_end-128.txt" >&2
        else
            echo "   skipped: not enough free disk" >&2
        fi
    fi
    say "7. Heavy: the whole route"
    for trial in ${TRIALS:-1}; do
        for name in ${CASES:-privacy-pools-32-32 railgun-2x2-16 railgun-1x2-16}; do
            if ! enough_disk; then
                echo "   $name fixture $trial skipped: not enough free disk" >&2
                continue
            fi
            if [ "$name" = leanvm-128-signatures ]; then
                run "$name:fixture$trial:full" full "$(xmss_trace)" "" "$name.fixture$trial.full"
                continue
            fi
            # shellcheck disable=SC2046
            set -- $(pool_case "$name")
            dir=$(trace_of "$1" "$2" "$3" "$trial")
            run "$name:fixture$trial:full" full "$dir" "$(y_of "$2" "$3/fixture-$trial")" "$name.fixture$trial.full"
        done
    done
fi
say "Logs are in $logs. To summarize them: python3 -B $here/summarize.py $logs"
printf '%s\n' "$work"
