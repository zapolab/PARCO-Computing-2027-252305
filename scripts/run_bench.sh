#!/bin/bash
# Usage: [OMP_NUM_THREADS=.. OMP_SCHEDULE=.. OMP_PROC_BIND=.. OMP_PLACES=..] \
#       scripts/run_bench.sh <0=seq|1=omp> <0=id|1=degree> [graph ...]      (default graphs: data/*.txt)
# Per graph: 1 warm-up run (discarded) + REPS measured runs.
set -euo pipefail

BIN=${BIN:-bin/release/tc}
REPS=${REPS:-10}
OMP_PROC_BIND=${OMP_PROC_BIND:-close}
OMP_PLACES=${OMP_PLACES:-core}
OMP_SCHEDULE=${OMP_SCHEDULE:-"dynamic,64"}
OMP_NUM_THREADS=${OMP_NUM_THREADS:-16}
VARIANT=${1:?usage: $0 <0=seq|1=omp> <0=id|1=degree> [graph ...]}
ORIENT=${2:?usage: $0 $1 <0=id|1=degree> [graph ...]}
shift 2
GRAPHS=("$@")
[[ ${#GRAPHS[@]} -gt 0 ]] || GRAPHS=(data/*.txt)

[[ -x "$BIN" ]] || { echo "binary '$BIN' not found: run 'make' first" >&2; exit 1; }

commit=$(git rev-parse --short HEAD 2>/dev/null || echo unknown)
printf "# date=%s host=%s commit=%s\n" \
    "$(date -Is)" "$(hostname)" "$commit"
printf "# build flags\n"
make --no-print-directory MODE="${MODE:-release}" print-flags | sed 's/^/# /'
printf "# hardware\n"
LC_ALL=C lscpu | grep -E '^(CPU\(s\)|Model name|Thread\(s\) per core|Core\(s\) per socket|Socket\(s\)|L1d cache|L1i cache|L2 cache|L3 cache|NUMA node\(s\)):' | sed 's/^/# /'
printf "# os-release\n"
sed -n 's/^PRETTY_NAME=/# OS: /p' /etc/os-release

for g in "${GRAPHS[@]}"; do
    # 1 warm-up run
    "$BIN" "$VARIANT" "$ORIENT" "$g" > /dev/null
    
    # REPS measured runs
    for ((r = 1; r <= REPS; r++)); do
        result=$("$BIN" "$VARIANT" "$ORIENT" "$g")
        printf "bind=%s places=%s sched_req=%s threads_req=%s rep=%s %s\n" \
            "${OMP_PROC_BIND:--}" "${OMP_PLACES:--}" \
            "${OMP_SCHEDULE:--}" "${OMP_NUM_THREADS:--}" "$r" "$result"
    done
done