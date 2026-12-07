#include "graph.h"
#include "utility.h"

#include <stdlib.h>

static int cmp_degree(const void *a, const void *b)
{
    const edge_t x = *(const edge_t *)a;
    const edge_t y = *(const edge_t *)b;
    return (x > y) - (x < y);
}

static edge_t scan_degrees(const csr_graph_t *g, edge_t *degrees, edge_t *sum)
{
    edge_t maximum = 0;
    if (sum != nullptr)
        *sum = 0;

    for (vertex_t v = 0; v < g->n; v++)
    {
        const edge_t degree = g->row_ptr[v + 1] - g->row_ptr[v];
        if (degrees != nullptr)
            degrees[v] = degree;
        if (degree > maximum)
            maximum = degree;
        if (sum != nullptr)
            *sum += degree;
    }

    return maximum;
}

edge_t graph_max_degree(const csr_graph_t *g)
{
    if (g == nullptr || g->row_ptr == nullptr)
        return 0;
    return scan_degrees(g, nullptr, nullptr);
}

int graph_degree_stats(const csr_graph_t *g, degree_stats_t *stats)
{
    if (g == nullptr || stats == nullptr || g->n == 0 || g->row_ptr == nullptr)
        return -1;

    edge_t *degrees = malloc_array(g->n, sizeof *degrees);
    if (degrees == nullptr)
        return -1;

    edge_t sum;
    const edge_t maximum = scan_degrees(g, degrees, &sum);
    qsort(degrees, g->n, sizeof *degrees, cmp_degree);

    const size_t percentile_rank = (size_t)g->n - (size_t)g->n / 100;
    *stats = (degree_stats_t){
        .average = (double)sum / (double)g->n,
        .maximum = maximum,
        .percentile_99 = degrees[percentile_rank - 1],
    };

    free(degrees);
    return 0;
}

int graph_orient_by_id(const csr_graph_t *g, csr_graph_t *out)
{
    *out = (csr_graph_t){};

    edge_t *row_ptr = calloc_array((size_t)g->n + 1, sizeof *row_ptr);
    vertex_t *col_idx = malloc_array(g->nnz / 2, sizeof *col_idx);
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
        {
            if (g->col_idx[e] > u)
                col_idx[w++] = g->col_idx[e];
        }
        row_ptr[u + 1] = w;
    }

    *out = (csr_graph_t){.n = g->n, .nnz = w, .row_ptr = row_ptr, .col_idx = col_idx};
    return 0;
}

int graph_orient_by_degree(const csr_graph_t *g, csr_graph_t *out)
{
    *out = (csr_graph_t){};
    const vertex_t n = g->n;

    const edge_t max_deg = graph_max_degree(g);

    vertex_t *order = malloc_array((size_t)n, sizeof *order);
    vertex_t *rank = malloc_array((size_t)n, sizeof *rank);
    vertex_t *first = calloc_array((size_t)max_deg + 2, sizeof *first);
    edge_t *row_ptr = malloc_array((size_t)n + 1, sizeof *row_ptr);
    vertex_t *col_idx = malloc_array(g->nnz / 2 + 1, sizeof *col_idx);
    if (order == nullptr || rank == nullptr || first == nullptr || row_ptr == nullptr || col_idx == nullptr)
    {
        free(order);
        free(rank);
        free(first);
        free(row_ptr);
        free(col_idx);
        return -1;
    }

    // Reorder by degree
    for (vertex_t u = 0; u < n; u++)
        first[g->row_ptr[u + 1] - g->row_ptr[u] + 1]++;
    for (edge_t d = 0; d <= max_deg; d++)
        first[d + 1] += first[d];
    for (vertex_t u = 0; u < n; u++)
    {
        const vertex_t r = first[g->row_ptr[u + 1] - g->row_ptr[u]]++;
        order[r] = u;
        rank[u] = r;
    }
    free(first);

    // CSR
    edge_t nnz = 0;
    for (vertex_t ru = 0; ru < n; ru++)
    {
        row_ptr[ru] = nnz;
        const vertex_t u = order[ru];

        for (edge_t e = g->row_ptr[u]; e < g->row_ptr[u + 1]; e++)
        {
            const vertex_t rv = rank[g->col_idx[e]];
            if (rv > ru)
                col_idx[nnz++] = rv;
        }
        qsort(col_idx + row_ptr[ru], nnz - row_ptr[ru], sizeof *col_idx, cmp_vertex);
    }
    row_ptr[n] = nnz;

    free(order);
    free(rank);
    *out = (csr_graph_t){.n = n, .nnz = nnz, .row_ptr = row_ptr, .col_idx = col_idx};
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
