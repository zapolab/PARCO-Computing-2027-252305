#include "loader.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct
{
    vertex_t *u;
    vertex_t *v;
    size_t count;
    size_t capacity;
} edge_list_t;

/* malloc for `count` array elements */
static void *alloc_array(size_t count, size_t elem_size)
{
    if (count > SIZE_MAX / elem_size)
        return nullptr;
    return malloc(count * elem_size);
}

/* Compare two `vertex_t` structures */
static int cmp_vertex(const void *a, const void *b)
{
    const vertex_t x = *(const vertex_t *)a;
    const vertex_t y = *(const vertex_t *)b;
    return (x > y) - (x < y);
}

/* Find the index of `key` in the sorted array ids[0..n-1] */
static vertex_t dense_id(const vertex_t *ids, size_t n, vertex_t key)
{
    size_t lo = 0, hi = n;
    while (lo < hi)
    {
        size_t mid = lo + (hi - lo) / 2;
        if (ids[mid] < key)
            lo = mid + 1;
        else
            hi = mid;
    }
    return (vertex_t)lo;
}

/* Adds an `u, v` edge to `el` */
static int edge_list_push(edge_list_t *el, vertex_t u, vertex_t v)
{
    if (el->count == el->capacity)
    {
        size_t cap = el->capacity ? 2 * el->capacity : 1024;
        vertex_t *nu = realloc(el->u, cap * sizeof *nu);
        if (nu == nullptr)
            return -1;
        el->u = nu;
        vertex_t *nv = realloc(el->v, cap * sizeof *nv);
        if (nv == nullptr)
            return -1;
        el->v = nv;
        el->capacity = cap;
    }
    el->u[el->count] = u;
    el->v[el->count] = v;
    el->count++;
    return 0;
}

/* Return whole file in a char buffer (NUL-terminated) */
static char *read_file(const char *path, size_t *size_out)
{
    FILE *f = fopen(path, "rb");
    if (f == nullptr)
    {
        perror(path);
        return nullptr;
    }
    char *buf = nullptr;
    long size = -1;
    if (fseek(f, 0, SEEK_END) == 0)
        size = ftell(f);
    if (size >= 0 && fseek(f, 0, SEEK_SET) == 0)
        buf = malloc((size_t)size + 1);
    if (buf == nullptr || fread(buf, 1, (size_t)size, f) != (size_t)size)
    {
        fprintf(stderr, "%s: cannot read file\n", path);
        free(buf);
        fclose(f);
        return nullptr;
    }
    fclose(f);
    buf[size] = '\0';
    *size_out = (size_t)size;
    return buf;
}

/* Parse char to 32 bits unsigned decimal. Advances pointer past the digits. */
static bool parse_uint(const char **pp, const char *end, uint64_t *out)
{
    const char *p = *pp;
    if (p == end || *p < '0' || *p > '9')
        return false;
    uint64_t x = 0;
    while (p < end && *p >= '0' && *p <= '9')
    {
        x = x * 10 + (uint64_t)(*p - '0');
        if (x > UINT32_MAX)
            return false;
        p++;
    }
    *pp = p;
    *out = x;
    return true;
}

static bool is_blank(char c) { return c == ' ' || c == '\t'; }

/* Parse `u v` line to `a` and `b`. Leaves pointer at the end of the line. */
static bool parse_pair(const char **pp, const char *end, uint64_t *a, uint64_t *b)
{
    const char *p = *pp;
    if (!parse_uint(&p, end, a) || p == end || !is_blank(*p))
        return false;
    while (p < end && is_blank(*p))
        p++;
    if (!parse_uint(&p, end, b))
        return false;
    if (p < end && !is_blank(*p) && *p != '\r' && *p != '\n')
        return false;
    while (p < end && *p != '\n')
        p++;
    *pp = p;
    return true;
}

static int parse_edges(const char *path, const char *buf, size_t size, edge_list_t *el)
{
    const char *p = buf;
    const char *const end = buf + size;
    size_t line = 1;

    while (p < end)
    {
        while (p < end && is_blank(*p))
            p++;
        if (p == end)
            break;
        if (*p == '\n')
        {
            line++;
            p++;
            continue;
        }
        if (*p == '\r')
        {
            p++;
            continue;
        } /* CRLF files */
        if (*p == '#' || *p == '%')
        { /* comment */
            while (p < end && *p != '\n')
                p++;
            continue;
        }

        uint64_t a, b;
        if (!parse_pair(&p, end, &a, &b))
        {
            fprintf(stderr, "%s:%zu: expected \"<u> <v>\" with ids < 2^32\n", path, line);
            return -1;
        }
        if (edge_list_push(el, (vertex_t)a, (vertex_t)b) != 0)
        {
            fprintf(stderr, "%s: out of memory\n", path);
            return -1;
        }
    }
    return 0;
}

int load_graph(const char *path, csr_graph_t *out)
{
    *out = (csr_graph_t){};

    char *text = nullptr;
    size_t size = 0;
    edge_list_t el = {};
    vertex_t *ids = nullptr;
    edge_t *row_ptr = nullptr;
    edge_t *cursor = nullptr;
    vertex_t *col_idx = nullptr;
    size_t n = 0;
    int rc = -1;

    /* Read and parse the text file into a raw edge list */
    text = read_file(path, &size);
    if (text == nullptr)
        goto done;
    if (parse_edges(path, text, size, &el) != 0)
        goto done;
    free(text);
    text = nullptr;
    const size_t m = el.count;

    /* Reject graph without edges */
    bool found_edge = false;
    for (size_t i = 0; i < m && !found_edge; i++)
        if (el.u[i] != el.v[i])
        {
            found_edge = true;
        }
    if (!found_edge)
    {
        fprintf(stderr, "%s: no edges (empty file or only self-loops)\n", path);
        goto done;
    }

    /* Parse sparse label nodes to dense [0, n-1] ids nodes */
    ids = alloc_array(2 * m, sizeof *ids);
    if (ids == nullptr)
        goto oom;

    memcpy(ids, el.u, m * sizeof *ids);
    memcpy(ids + m, el.v, m * sizeof *ids);
    qsort(ids, 2 * m, sizeof *ids, cmp_vertex);
    for (size_t i = 0; i < 2 * m; i++)
        if (n == 0 || ids[i] != ids[n - 1])
            ids[n++] = ids[i];

    if (n > UINT32_MAX)
        goto oom;
    for (size_t i = 0; i < m; i++)
    {
        el.u[i] = dense_id(ids, n, el.u[i]);
        el.v[i] = dense_id(ids, n, el.v[i]);
    }

    /* CSR */
    row_ptr = calloc(n + 1, sizeof *row_ptr);
    if (row_ptr == nullptr)
        goto oom;
    for (size_t i = 0; i < m; i++)
    {
        // Skip self-loops
        if (el.u[i] == el.v[i])
            continue;
        // Count vertex degree
        row_ptr[el.u[i] + 1]++;
        row_ptr[el.v[i] + 1]++;
    }
    for (size_t v = 0; v < n; v++)
        // Prefix sum
        row_ptr[v + 1] += row_ptr[v];

    col_idx = alloc_array(row_ptr[n], sizeof *col_idx);
    cursor = alloc_array(n, sizeof *cursor);
    if (col_idx == nullptr || cursor == nullptr)
        goto oom;

    memcpy(cursor, row_ptr, n * sizeof *cursor);
    for (size_t i = 0; i < m; i++)
    {
        // Skip self-loops
        if (el.u[i] == el.v[i])
            continue;
        // Fill col_idx
        col_idx[cursor[el.u[i]]++] = el.v[i];
        col_idx[cursor[el.v[i]]++] = el.u[i];
    }

    /* Reorder and deduplicate entries of CSR */
    edge_t begin = 0, written = 0;
    for (size_t v = 0; v < n; v++)
    {
        const edge_t end = row_ptr[v + 1];
        qsort(col_idx + begin, end - begin, sizeof *col_idx, cmp_vertex);

        const edge_t row_start = written;
        for (edge_t i = begin; i < end; i++)
            if (written == row_start || col_idx[i] != col_idx[written - 1])
                col_idx[written++] = col_idx[i];
        // New row final boundary
        row_ptr[v + 1] = written;
        begin = end;
    }

    /* Save memory and pass ownership */
    vertex_t *shrunk = realloc(col_idx, written * sizeof *col_idx);
    if (shrunk != nullptr)
        col_idx = shrunk;

    out->n = (vertex_t)n;
    out->nnz = written;
    out->row_ptr = row_ptr;
    out->col_idx = col_idx;
    row_ptr = nullptr;
    col_idx = nullptr;
    rc = 0;
    goto done;

/* Cleanup */
oom:
    fprintf(stderr, "%s: out of memory\n", path);
done:
    free(text);
    free(el.u);
    free(el.v);
    free(ids);
    free(cursor);
    free(row_ptr);
    free(col_idx);
    return rc;
}