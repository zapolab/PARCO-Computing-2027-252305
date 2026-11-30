# PARCO-Computing-2027-252305

Exact triangle counting on undirected graphs.
Introduction to Parallel Computing - Deliverable 1.

## Environment

Open the folder in VS Code and run **Dev Containers: Reopen in Container**.
The container has GCC 13, make, OpenMP, perf, Valgrind and Python (pandas, matplotlib).

`.devcontainer/devcontainer.json` is written for **rootless Podman**
(`--userns=keep-id`, SELinux label disabled). With Docker, delete the first two
entries of `runArgs`.

**VS Code as Flatpak + Podman on the host (via host-spawn).** add to the VS Code *user* settings:

```json
"dev.containers.dockerPath": "host-spawn",
"dev.containers.dockerArgs": [
    "podman"
]
```

## Build

```bash
make            # optimized build      -> bin/release/tc
make debug      # -O0 -g3 (gdb, valgrind) -> bin/debug/tc
make asan       # AddressSanitizer + UBSan -> bin/asan/tc
make clean
make help       # list all targets
```

Optional: `make MARCH=-march=native` (do not copy such binaries to other machines).

## Data

Put graph files in `data/` as plain text.

## Run

```bash
./bin/release/tc data/ca-AstroPh.txt
OMP_NUM_THREADS=4 OMP_PLACES=cores OMP_PROC_BIND=close ./bin/release/tc data/ca-AstroPh.txt
```

The program prints one `key=value` line (graph, n, nnz, threads, triangles,
load_s, count_s).

## Test

```bash
make test        # triangle counts on the tiny graphs in tests/graphs
```

## Profiling

```bash
make perf-stat GRAPH=data/ca-AstroPh.txt THREADS=4
make perf-record GRAPH=data/ca-AstroPh.txt && make perf-report
make memcheck                    # valgrind memcheck on a tiny graph
make cachegrind GRAPH=tests/graphs/small.txt && make cachegrind-report
```

Output goes to `results/profiling/`.

## Benchmarks on the cluster (PBS)

```bash
# on the cluster, from the repository root
module load GCC/13.2.0
qsub scripts/job.pbs
qstat -u $USER
```

The job rebuilds the code, then runs `scripts/run_bench.sh`
(graphs x thread counts x `close`/`spread` binding x 5 runs).
Raw samples and run metadata (git commit, compiler, flags, CPU) are saved in
`results/run_<timestamp>/`. The same script works locally: `bash scripts/run_bench.sh`.

## Layout

```
include/      graph.h  loader.h  tc_seq.h
src/          main.c   loader.c  tc_seq.c  graph.c
scripts/      run_bench.sh  job.pbs
tests/        graphs/  expected.txt  run_tests.sh
data/         datasets
results/      raw timing samples
.devcontainer/
```

