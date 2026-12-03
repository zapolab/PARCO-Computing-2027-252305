#ifndef TC_SEQ_H
#define TC_SEQ_H

#include "graph.h"

/* Sequential triangle counter. `g` must be oriented */
[[nodiscard]] uint64_t tc_seq(const csr_graph_t *g);

#endif
