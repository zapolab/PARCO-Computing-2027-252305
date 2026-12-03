#ifndef LOADER_H
#define LOADER_H

#include "graph.h"

/* Reads an edge list and builds an undirected graph in CSR format. */
[[nodiscard]] int load_graph(const char *path, csr_graph_t *out);

#endif