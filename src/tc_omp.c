#include "tc_omp.h"

uint64_t tc_omp(const csr_graph_t *g)
{
    uint64_t triangles = 0;
    vertex_t n = g->n;

#pragma omp parallel for default(none) shared(g, n) schedule(runtime) reduction(+ : triangles)
    for (vertex_t u = 0; u < n; u++)
    {
        const vertex_t *const u_end = g->col_idx + g->row_ptr[u + 1];

        for (const vertex_t *pv = g->col_idx + g->row_ptr[u]; pv < u_end; pv++)
        {
            const vertex_t v = *pv;

            // Intersection between N+(u) and N+(v) with a merge of the two sorted lists
            const vertex_t *x = pv + 1;
            const vertex_t *y = g->col_idx + g->row_ptr[v];
            const vertex_t *const y_end = g->col_idx + g->row_ptr[v + 1];

            while (x < u_end && y < y_end)
            {
                if (*x < *y)
                    x++;
                else if (*x > *y)
                    y++;
                else
                {
                    triangles++;
                    x++;
                    y++;
                }
            }
        }
    }
    return triangles;
}