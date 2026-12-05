#ifndef TC_OMP_H
#define TC_OMP_H

#include <stdint.h>
#include "graph.h"

/* Parallel triangle counter. Same algorithm and same input as tc_seq */
[[nodiscard]] uint64_t tc_omp(const csr_graph_t *g);

#endif