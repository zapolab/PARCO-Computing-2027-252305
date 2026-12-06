#!/bin/bash
# Usage: [OMP_NUM_THREADS=.. OMP_SCHEDULE=.. OMP_PROC_BIND=.. OMP_PLACES=..] \
#       scripts/run_bench.sh <0=seq|1=omp> <0=id|1=degree> [graph ...]      (default graphs: data/*.txt)
# Env: BIN (default bin/release/tc), REPS (default 5).
# Per graph: 1 warm-up run (discarded) + REPS measured runs.
set -euo pipefail

BIN=${BIN:-bin/release/tc}
REPS=${REPS:-5}
VARIANT=${1:?usage: $0 <0=seq|1=omp> <0=id|1=degree> [graph ...]}
ORIENT=${2:?usage: $0 $1 <0=id|1=degree> [graph ...]}
shift
GRAPHS=("$@")
[[ ${#GRAPHS[@]} -gt 0 ]] || GRAPHS=(data/*.txt)

[[ -x "$BIN" ]] || { echo "binary '$BIN' not found: run 'make' first" >&2; exit 1; }

commit=$(git rev-parse --short HEAD 2>/dev/null || echo unknown)
printf "# date=%s host=%s commit=%s compiler=%s\n" \
    "$(date -Is)" "$(hostname)" "$commit" "$(gcc --version | head -n1)"
printf "# cpu=%s\n" "$(lscpu | sed -n 's/^Model name: *//p')"

for g in "${GRAPHS[@]}"; do
    # 1 warm-up run
    "$BIN" "$VARIANT" "$ORIENT" "$g" > /dev/null
    
    # REPS measured runs
    for ((r = 1; r <= REPS; r++)); do
        printf "bind=%s places=%s sched_req=%s threads_req=%s rep=%s " \
            "${OMP_PROC_BIND:--}" "${OMP_PLACES:--}" \
            "${OMP_SCHEDULE:--}" "${OMP_NUM_THREADS:--}" "$r"
        "$BIN" "$VARIANT" "$ORIENT" "$g"
    done
done