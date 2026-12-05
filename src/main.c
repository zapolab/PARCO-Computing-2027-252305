#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <omp.h>

#include "graph.h"
#include "loader.h"
#include "tc_omp.h"
#include "tc_seq.h"

int main(int argc, char *argv[])
{
    if (argc != 3)
    {
        fprintf(stderr, "usage: %s <edge_list.txt> <0=seq|1=omp>\n", argv[0]);
        return EXIT_FAILURE;
    }
    const char *path = argv[1];
    const int parallel = atoi(argv[2]);

    csr_graph_t g = {};

    /* Load and preprocess graph */
    double t0 = omp_get_wtime();
    if (load_graph(path, &g) != 0)
    {
        fprintf(stderr, "error: cannot load '%s'\n", path);
        return EXIT_FAILURE;
    }
    double t_load = omp_get_wtime() - t0;

    /* Orient graph: (u -> v, u < v) */
    csr_graph_t dag = {};
    t0 = omp_get_wtime();
    if (graph_orient_by_id(&g, &dag) != 0)
    {
        fprintf(stderr, "error: out of memory while orienting the graph\n");
        graph_free(&g);
        return EXIT_FAILURE;
    }
    double t_orient = omp_get_wtime() - t0;

    /* Counting */
    t0 = omp_get_wtime();
    uint64_t triangles = parallel ? tc_omp(&dag) : tc_seq(&dag);
    double t_count = omp_get_wtime() - t0;

    /* Result and exit */
    printf("graph=%s variant=%d n=%" PRIu32 " nnz=%" PRIu64 " threads=%d triangles=%" PRIu64
           " load_s=%.6f orient_s=%.6f count_s=%.6f\n",
           path, parallel, g.n, g.nnz, parallel ? omp_get_max_threads() : 1,
           triangles, t_load, t_orient, t_count);

    graph_free(&dag);
    graph_free(&g);
    return EXIT_SUCCESS;
}