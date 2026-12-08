# PARCO-Computing-2027-252305

Introduction to Parallel Computing - Deliverable 1: **exact triangle counting on undirected graphs**.

## Build

```bash
make            # optimized build      -> bin/release/tc
make debug      # -O0 -g3 (gdb, valgrind) -> bin/debug/tc
make asan       # AddressSanitizer + UBSan -> bin/asan/tc
make clean
make distclean  # remove build/, bin/ and profiling output
make help       # list all targets
```

`make` and `make release` build the optimized binary. The `debug` and `asan`
targets select the corresponding build modes; equivalently, a mode can be
selected directly with `make MODE=debug build`. Optional flags can be passed
through `MARCH` and `EXTRA_CFLAGS`. Do not copy binaries built with
`MARCH=-march=native` to machines with different CPUs.

## Test

```bash
make test        # triangle counts on the tiny graphs in tests/graphs
```

The test script runs both counting variants with both orientations and checks
the expected triangle counts and degree statistics.

## Data

Datasets are available at [https://snap.stanford.edu/data](https://snap.stanford.edu/data).  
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

## Profiling

```bash
make perf-stat GRAPH=data/ca-AstroPh.txt THREADS=4
make memcheck                    # valgrind memcheck on a tiny graph (ORIENT=0|1)
make cachegrind GRAPH=tests/graphs/small.txt && make cachegrind-report
```

`perf-stat` repeats each run five times by default.

## Benchmarks on the cluster (PBS)

```bash
# on the cluster, from the repository root
qsub scripts/tc_seq_id.pbs
qsub scripts/tc_seq_degree.pbs
qsub scripts/tc_omp_id.pbs
qsub scripts/tc_omp_degree.pbs
qsub scripts/tc_omp_sched.pbs
qstat -u $USER
```

Each job loads GCC 13.2.0 on the cluster and rebuilds the release binary. The
sequential jobs run one orientation; the OpenMP jobs sweep 1, 2, 4, 8, and 16
threads. All jobs benchmark every `data/*.txt` graph, with one warm-up and ten
measured runs per graph. The scheduling job compares `static`, `dynamic,1`,
`dynamic,256`, and `OMP_PROC_BIND=spread` against the default
`OMP_PLACES=cores`, `OMP_PROC_BIND=close`, and `OMP_SCHEDULE=dynamic,64`.

PBS output is written to `results/tc_seq_id.out`, `results/tc_seq_degree.out`,
`results/tc_omp_id.out`, `results/tc_omp_degree.out`, or
`results/tc_omp_sched.out`. The benchmark script prints run metadata and
samples there; it does not create timestamped result directories. To run it
locally, build first and pass the variant and orientation (optional graph paths
default to `data/*.txt`):

```bash
OMP_NUM_THREADS=4 OMP_PLACES=cores OMP_PROC_BIND=close \
    scripts/run_bench.sh 1 1 data/ca-AstroPh.txt
```

Set `REPS` to change the number of measured repetitions, for example
`REPS=3 scripts/run_bench.sh 1 1 data/ca-AstroPh.txt`.
