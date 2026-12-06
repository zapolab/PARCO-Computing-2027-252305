#include "utility.h"

#include <stdint.h>
#include <stdlib.h>
#include "graph.h"

static bool array_size(size_t count, size_t elem_size, size_t *bytes)
{
    if (elem_size != 0 && count > SIZE_MAX / elem_size)
        return false;
    *bytes = count * elem_size;
    return true;
}

void *malloc_array(size_t count, size_t elem_size)
{
    size_t bytes;
    if (!array_size(count, elem_size, &bytes))
        return nullptr;
    return malloc(bytes);
}

void *calloc_array(size_t count, size_t elem_size)
{
    size_t bytes;
    if (!array_size(count, elem_size, &bytes))
        return nullptr;
    return calloc(count, elem_size);
}

int cmp_vertex(const void *a, const void *b)
{
    const vertex_t x = *(const vertex_t *)a;
    const vertex_t y = *(const vertex_t *)b;
    return (x > y) - (x < y);
}