FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential gdb make \
        valgrind libc6-dbg \
        linux-tools-common linux-tools-generic \
        python3 python3-pandas python3-matplotlib \
        curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN PERF_BIN="$(find -L /usr/lib/linux-tools /usr/lib/linux-tools-* -name perf -type f 2>/dev/null | head -n1)"; \
    test -n "$PERF_BIN" || { echo "perf binary not found" >&2; exit 1; }; \
    ln -sf "$PERF_BIN" /usr/local/bin/perf
