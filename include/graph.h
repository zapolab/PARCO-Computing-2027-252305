#ifndef GRAPH_H
#define GRAPH_H

#include <stdint.h>

/* Vertex ids are renumbered to 0..n-1 by the loader.
 * Edge offsets get 64 bits so that large graphs (e.g. RMAT) do not overflow. */
typedef uint32_t vertex_t;
typedef uint64_t edge_t;

/* Graph in CSR (compressed sparse row) format, no values array (unweighted).
 *
 *   neighbours of v  =  col_idx[ row_ptr[v] .. row_ptr[v+1]-1 ]
 *   degree of v      =  row_ptr[v+1] - row_ptr[v]
 *
 *   row_ptr : n+1 entries
 *   col_idx : nnz entries, sorted inside each row
 *
 * Whether the stored graph is symmetric (both directions) or oriented
 * (u -> v only if u precedes v) is decided by the loader/kernels, hence the
 * neutral name `nnz` instead of "number of edges".
 */
typedef struct {
    vertex_t  n;
    edge_t    nnz;
    edge_t   *row_ptr;
    vertex_t *col_idx;
} csr_graph_t;

/* Releases the arrays and leaves the struct empty (pointers = nullptr). */
void graph_free(csr_graph_t *g);

#endif /* GRAPH_H */
