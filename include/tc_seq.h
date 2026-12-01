#ifndef TC_SEQ_H
#define TC_SEQ_H

#include <stdint.h>
#include "graph.h"

/* Sequential exact triangle counter (reference implementation).
 * Every triangle must be counted exactly once. */
[[nodiscard]] uint64_t tc_seq(const csr_graph_t *g);

#endif /* TC_SEQ_H */
