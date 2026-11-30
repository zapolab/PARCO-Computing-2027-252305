#!/bin/bash
# Strong-scaling sweep: graphs x binding x threads x repetitions.
# Run from the repository root:  bash scripts/run_bench.sh
# Output: results/run_<timestamp>/{meta.txt, samples.txt}  (raw samples, one line per run)
#
# Environment variables:
#   BIN      binary to run               (default bin/release/tc)
#   GRAPHS   space-separated graph files (default data/*.txt)
#   THREADS  thread counts               (default "1 2 4 8")
#   BINDS    OMP_PROC_BIND values        (default "close spread")
#   REPS     runs per configuration      (default 5)
#   OUT_DIR  output directory
set -euo pipefail

BIN=${BIN:-bin/release/tc}
GRAPHS=${GRAPHS:-$(ls data/*.txt 2>/dev/null || true)}
THREADS=${THREADS:-"1 2 4 8"}
BINDS=${BINDS:-"close spread"}
REPS=${REPS:-5}
OUT_DIR=${OUT_DIR:-results/run_$(date +%Y%m%d_%H%M%S)}

[[ -x "$BIN" ]]     || { echo "binary '$BIN' not found: run 'make' first" >&2; exit 1; }
[[ -n "$GRAPHS" ]]  || { echo "no graphs in data/" >&2; exit 1; }

mkdir -p "$OUT_DIR"

# ---- everything needed to reproduce the run
commit=$(git rev-parse HEAD 2>/dev/null || echo "unknown")
[[ -n "$(git status --porcelain 2>/dev/null)" ]] && commit+=" (uncommitted changes!)"
{
    echo "date:     $(date -Is)"
    echo "host:     $(hostname)"
    echo "commit:   $commit"
    echo "compiler: $(gcc --version | head -n1)"
    echo "build:    $(make -s print-flags)"
    echo "graphs:   $GRAPHS"
    echo "threads:  $THREADS"
    echo "binds:    $BINDS"
    echo "reps:     $REPS"
    echo "OMP_PLACES=cores"
    lscpu | grep -E "Model name|Socket|Core|NUMA node\(s\)" || true
} > "$OUT_DIR/meta.txt"

export OMP_PLACES=cores

for g in $GRAPHS; do
    OMP_NUM_THREADS=1 "$BIN" "$g" > /dev/null          
    
    # warm-up (file cache)
    for b in $BINDS; do
        for t in $THREADS; do
            for ((r = 1; r <= REPS; r++)); do
                printf "bind=%s threads_req=%s rep=%s " "$b" "$t" "$r"
                OMP_PROC_BIND=$b OMP_NUM_THREADS=$t "$BIN" "$g"
            done
        done
    done
done | tee "$OUT_DIR/samples.txt"

echo "saved in $OUT_DIR" >&2
