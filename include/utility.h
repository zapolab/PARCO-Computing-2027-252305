#ifndef UTILITY_H
#define UTILITY_H

#include <stddef.h>

void *malloc_array(size_t count, size_t elem_size);
void *calloc_array(size_t count, size_t elem_size);
int cmp_vertex(const void *a, const void *b);

#endif