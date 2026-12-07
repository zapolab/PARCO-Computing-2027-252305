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

Put undirected graph files in `data/` as plain text.

## Run

```bash
./bin/release/tc 0 0 data/ca-AstroPh.txt
OMP_NUM_THREADS=4 OMP_PLACES=cores OMP_PROC_BIND=close ./bin/release/tc 1 1 data/ca-AstroPh.txt
```

Arguments are `<0=seq|1=omp> <0=id|1=degree> <edge_list.txt>`:

* `variant=0` runs the sequential counter; `variant=1` runs the OpenMP counter.
* `orient=0` orients each edge from the lower to the higher vertex ID.
* `orient=1` orients each edge by degree.

## Test

```bash
make test        # triangle counts on the tiny graphs in tests/graphs
```

## Profiling

```bash
make perf-stat GRAPH=data/ca-AstroPh.txt THREADS=4
make perf-record GRAPH=data/ca-AstroPh.txt && make perf-report
make memcheck                    # valgrind memcheck on a tiny graph (ORIENT=0|1)
make cachegrind GRAPH=tests/graphs/small.txt && make cachegrind-report
```

Output goes to `results/profiling/`.

## Benchmarks on the cluster (PBS)

```bash
# on the cluster, from the repository root
qsub scripts/tc_seq_id.pbs
qsub scripts/tc_seq_degree.pbs
qsub scripts/tc_omp_id.pbs
qsub scripts/tc_omp_degree.pbs
qstat -u $USER
```

Each job loads GCC 13.2.0 and rebuilds the release binary. The sequential jobs
run one orientation; the OpenMP jobs sweep 1, 2, 4, 8, and 16 threads. All jobs
benchmark every `data/*.txt` graph, with one warm-up and ten measured runs per
graph. OpenMP defaults to `OMP_PLACES=cores`, `OMP_PROC_BIND=close`, and
`OMP_SCHEDULE=dynamic,64`.

PBS output is written to `results/tc_seq.out` or `results/tc_omp.out`. The
benchmark script prints run metadata and samples there; it does not create
timestamped result directories. To run it locally, build first and pass the
variant and orientation (optional graph paths default to `data/*.txt`):

```bash
OMP_NUM_THREADS=4 OMP_PLACES=cores OMP_PROC_BIND=close \
    scripts/run_bench.sh 1 1 data/ca-AstroPh.txt
```

Set `REPS` to change the number of measured repetitions, for example
`REPS=3 scripts/run_bench.sh 1 1 data/ca-AstroPh.txt`. The script also accepts
`BIN` to select a different executable.

## Layout

```
include/      graph.h  loader.h  utility.h  tc_seq.h  tc_omp.h
src/          main.c   loader.c  utility.c  tc_seq.c  tc_omp.c  graph.c
scripts/      run_bench.sh  tc_{seq,omp}_{id,degree}.pbs
tests/        graphs/  expected.txt  run_tests.sh
data/         datasets
results/      profiling data and PBS output
.devcontainer/
```
