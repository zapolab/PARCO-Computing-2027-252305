#ifndef GRAPH_H
#define GRAPH_H

#include <stdint.h>

typedef uint32_t vertex_t;
typedef uint64_t edge_t;

/* Graph in CSR format */
typedef struct
{
    vertex_t n;
    edge_t nnz;
    edge_t *row_ptr;
    vertex_t *col_idx;
} csr_graph_t;

/* Builds the oriented graph of a symmetric CSR graph by id: edge `u -> v` is kept only if `u < v` */
[[nodiscard]] int graph_orient_by_id(const csr_graph_t *g, csr_graph_t *out);

/* Builds the oriented graph of a symmetric CSR graph by degree: edge `u -> v` is kept only if (deg(u), u) < (deg(v), v) */
[[nodiscard]] int graph_orient_by_degree(const csr_graph_t *g, csr_graph_t *out);

/* Release resources. */
void graph_free(csr_graph_t *g);

#endif
