#ifndef LOADER_H
#define LOADER_H

#include "graph.h"

/* Reads a SNAP-style edge list (plain text, '#' comment lines, one "u v" pair
 * per line, possibly CRLF line endings) and builds a simple undirected graph
 * in CSR format.
 *
 * Planned steps (see Deliverable 1, slide 7):
 *   1. parse the file, skip comments / blank lines
 *   2. drop self-loops
 *   3. renumber vertex ids to 0..n-1
 *   4. symmetrize (add both directions)
 *   5. sort and remove duplicates
 *   6. build row_ptr with a prefix sum
 *
 * Returns 0 on success (caller must call graph_free), non-zero on error
 * (in that case *out is left empty).
 */
[[nodiscard]] int graph_load(const char *path, csr_graph_t *out);

#endif /* LOADER_H */
