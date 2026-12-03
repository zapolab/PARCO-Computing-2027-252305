#include "graph.h"

#include <stdlib.h>

int graph_orient_by_id(const csr_graph_t *g, csr_graph_t *out)
{
    *out = (csr_graph_t){};

    edge_t *row_ptr = calloc((size_t)g->n + 1, sizeof *row_ptr);
    vertex_t *col_idx = malloc((g->nnz / 2 > 0 ? g->nnz / 2 : 1) * sizeof *col_idx);
    if (row_ptr == nullptr || col_idx == nullptr)
    {
        free(row_ptr);
        free(col_idx);
        return -1;
    }

    edge_t w = 0;
    for (vertex_t u = 0; u < g->n; u++)
    {
        for (edge_t e = g->row_ptr[u]; e < g->row_ptr[u + 1]; e++)
            if (g->col_idx[e] > u)
                col_idx[w++] = g->col_idx[e];
        row_ptr[u + 1] = w;
    }

    *out = (csr_graph_t){.n = g->n, .nnz = w, .row_ptr = row_ptr, .col_idx = col_idx};
    return 0;
}

void graph_free(csr_graph_t *g)
{
    if (g == nullptr)
        return;
    free(g->row_ptr);
    free(g->col_idx);
    *g = (csr_graph_t){};
}
