/*
 * Triangle counting - driver.
 *
 * usage:  ./bin/release/tc <edge_list.txt>
 *
 * Prints ONE line on stdout (key=value pairs) so that scripts can parse it:
 *   graph=... n=... nnz=... threads=... triangles=... load_s=... count_s=...
 * Loading/preprocessing and counting are timed separately.
 * Thread count / binding come from OMP_NUM_THREADS, OMP_PLACES, OMP_PROC_BIND.
 */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <omp.h>

#include "graph.h"
#include "loader.h"
#include "tc_seq.h"

int main(int argc, char *argv[])
{
    if (argc != 2) {
        fprintf(stderr, "usage: %s <edge_list.txt>\n", argv[0]);
        return EXIT_FAILURE;
    }
    const char *path = argv[1];

    csr_graph_t g = {};

    /* ---- input + preprocessing ---- */
    double t0 = omp_get_wtime();
    if (graph_load(path, &g) != 0) {
        fprintf(stderr, "error: cannot load '%s'\n", path);
        return EXIT_FAILURE;
    }
    double t_load = omp_get_wtime() - t0;

    /* ---- counting phase ---- */
    t0 = omp_get_wtime();
    uint64_t triangles = tc_seq(&g);
    double t_count = omp_get_wtime() - t0;

    printf("graph=%s n=%" PRIu32 " nnz=%" PRIu64 " threads=%d triangles=%" PRIu64
           " load_s=%.6f count_s=%.6f\n",
           path, g.n, g.nnz, omp_get_max_threads(), triangles, t_load, t_count);

    graph_free(&g);
    return EXIT_SUCCESS;
}
