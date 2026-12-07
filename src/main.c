#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <omp.h>

#include "graph.h"
#include "loader.h"
#include "tc_omp.h"
#include "tc_seq.h"
#include "utility.h"

int main(int argc, char *argv[])
{
    if (argc != 4)
    {
        fprintf(stderr, "usage: %s <0=seq|1=omp> <0=id|1=degree> <edge_list.txt>\n", argv[0]);
        return EXIT_FAILURE;
    }
    const int parallel = atoi(argv[1]);
    const int by_degree = atoi(argv[2]);
    const char *path = argv[3];

    csr_graph_t g = {};

    /* Load graph */
    double t0 = omp_get_wtime();
    if (load_graph(path, &g) != 0)
    {
        fprintf(stderr, "error: cannot load '%s'\n", path);
        return EXIT_FAILURE;
    }
    double t_load = omp_get_wtime() - t0;

    degree_stats_t degree_stats;
    if (graph_degree_stats(&g, &degree_stats) != 0)
    {
        fprintf(stderr, "error: out of memory while computing degree statistics\n");
        graph_free(&g);
        return EXIT_FAILURE;
    }

    /* Orient graph: by id (u -> v, u < v) or by degree (towards the higher-degree endpoint) */
    csr_graph_t dag = {};
    t0 = omp_get_wtime();
    if ((by_degree ? graph_orient_by_degree(&g, &dag) : graph_orient_by_id(&g, &dag)) != 0)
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
    printf("graph=%s variant=%d orient=%d n=%" PRIu32 " nnz=%" PRIu64 " threads=%d triangles=%" PRIu64
           " d_avg=%.6f d_max=%" PRIu64 " d_99=%" PRIu64
           " load_s=%.6f orient_s=%.6f count_s=%.6f\n",
           path, parallel, by_degree, g.n, g.nnz, parallel ? omp_get_max_threads() : 1,
           triangles, degree_stats.average, degree_stats.maximum, degree_stats.percentile_99,
           t_load, t_orient, t_count);

    graph_free(&dag);
    graph_free(&g);
    return EXIT_SUCCESS;
}