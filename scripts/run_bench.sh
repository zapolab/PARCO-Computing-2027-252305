#!/bin/bash
# Usage: [OMP_NUM_THREADS=.. OMP_SCHEDULE=.. OMP_PROC_BIND=.. OMP_PLACES=..] \
#       scripts/run_bench.sh <0=seq|1=omp> [graph ...]      (default graphs: data/*.txt)
# Env: BIN (default bin/release/tc), REPS (default 5).
# Per graph: 1 warm-up run (discarded) + REPS measured runs.
set -euo pipefail

BIN=${BIN:-bin/release/tc}
REPS=${REPS:-5}
variant=${1:?usage: $0 <0=seq|1=omp> [graph ...]}
shift
graphs=("$@")
[[ ${#graphs[@]} -gt 0 ]] || graphs=(data/*.txt)

[[ -x "$BIN" ]] || { echo "binary '$BIN' not found: run 'make' first" >&2; exit 1; }

commit=$(git rev-parse --short HEAD 2>/dev/null || echo unknown)
printf "# date=%s host=%s commit=%s compiler=%s\n" \
    "$(date -Is)" "$(hostname)" "$commit" "$(gcc --version | head -n1)"
printf "# cpu=%s\n" "$(lscpu | sed -n 's/^Model name: *//p')"

for g in "${graphs[@]}"; do
    # 1 warm-up run
    "$BIN" "$variant" "$g" > /dev/null
    
    # REPS measured runs
    for ((r = 1; r <= REPS; r++)); do
        printf "bind=%s places=%s sched_req=%s threads_req=%s rep=%s " \
            "${OMP_PROC_BIND:--}" "${OMP_PLACES:--}" \
            "${OMP_SCHEDULE:--}" "${OMP_NUM_THREADS:--}" "$r"
        "$BIN" "$variant" "$g"
    done
done