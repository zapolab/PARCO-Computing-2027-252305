#include "graph.h"

#include <stdlib.h>

void graph_free(csr_graph_t *g)
{
    if (g == nullptr)
        return;
    free(g->row_ptr);
    free(g->col_idx);
    *g = (csr_graph_t){};
}
