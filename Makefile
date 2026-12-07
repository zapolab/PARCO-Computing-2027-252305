# Triangle counting - build, test and profiling targets.   Run `make help`.

# ----------------------------------------------------------------- toolchain
ifeq ($(origin CC),default)
CC := gcc
endif

STD   := -std=gnu2x
WARN  := -Wall -Wextra -Wpedantic
OMP   := -fopenmp
MARCH ?=

# --------------------------------------------------------------- build modes
#   release : -O3 + debug symbols (needed by perf annotate / cachegrind)
#   debug   : -O0, for gdb and valgrind memcheck
#   asan    : AddressSanitizer + UBSan (cannot be combined with valgrind)
MODE ?= release
ifeq ($(MODE),release)
OPT := -O3 -g -fno-omit-frame-pointer -DNDEBUG
else ifeq ($(MODE),debug)
OPT := -O0 -g3
else ifeq ($(MODE),asan)
OPT := -O1 -g -fno-omit-frame-pointer
SAN := -fsanitize=address,undefined
else
$(error Unknown MODE '$(MODE)' (release | debug | asan))
endif

CPPFLAGS := -Iinclude
CFLAGS   := $(STD) $(WARN) $(OPT) $(SAN) $(OMP) $(MARCH) $(EXTRA_CFLAGS)
LDFLAGS  := $(OMP) $(SAN)
LDLIBS   := -lm

# ------------------------------------------------------------------- layout
SRC_DIR   := src
BUILD_DIR := build/$(MODE)
BIN_DIR   := bin/$(MODE)
BIN       := $(BIN_DIR)/tc
SRCS      := $(wildcard $(SRC_DIR)/*.c)
OBJS      := $(patsubst $(SRC_DIR)/%.c,$(BUILD_DIR)/%.o,$(SRCS))
DEPS      := $(OBJS:.o=.d)

# ---------------------------------------------------------- run parameters
GRAPH          ?= data/ca-AstroPh.txt
MEMCHECK_GRAPH ?= tests/graphs/small.txt
VARIANT        ?= 0
ORIENT		   ?= 0
THREADS        ?= 1
PROF_DIR       := results/profiling
PERF_REPS      ?= 5
PERF_EVENTS    ?= cycles,instructions,cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses

.DEFAULT_GOAL := all
.PHONY: all release debug asan build test clean distclean print-flags help \
        perf-stat perf-record perf-report memcheck cachegrind cachegrind-report

all: release ## Build the optimized binary (bin/release/tc)

release debug asan:
	@$(MAKE) --no-print-directory MODE=$@ build

build: $(BIN)
	@:

$(BIN): $(OBJS) | $(BIN_DIR)
	$(CC) $(CFLAGS) $(OBJS) -o $@ $(LDFLAGS) $(LDLIBS)

$(BUILD_DIR)/%.o: $(SRC_DIR)/%.c | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) -MMD -MP -c $< -o $@

$(BUILD_DIR) $(BIN_DIR) $(PROF_DIR):
	@mkdir -p $@

-include $(DEPS)

# --------------------------------------------------------------------- test
test: release ## Check triangle counts on the tiny graphs in tests/graphs
	@tests/run_tests.sh $(BIN)

# ---------------------------------------------------------------- profiling
# NOTE: perf/valgrind measure the whole process, i.e. loading + counting.

perf-stat: release | $(PROF_DIR) ## perf stat: HW counters (VARIANT=0|1, GRAPH=..., THREADS=...)
	OMP_NUM_THREADS=$(THREADS) perf stat -r $(PERF_REPS) -e $(PERF_EVENTS) $(BIN) $(VARIANT) $(ORIENT) $(GRAPH)

perf-record: release | $(PROF_DIR) ## perf record -g -> results/profiling/perf.data
	OMP_NUM_THREADS=$(THREADS) perf record -g -o $(PROF_DIR)/perf.data $(BIN) $(VARIANT) $(ORIENT) $(GRAPH)

perf-report: ## Browse results/profiling/perf.data
	perf report -i $(PROF_DIR)/perf.data

memcheck: debug ## valgrind memcheck on a tiny graph, both variants (MEMCHECK_GRAPH=...)
	for v in 0 1; do \
		OMP_NUM_THREADS=1 valgrind --leak-check=full --show-leak-kinds=all --error-exitcode=1 \
			bin/debug/tc $$v $(ORIENT) $(MEMCHECK_GRAPH) || exit 1; \
	done

cachegrind: release | $(PROF_DIR) ## cachegrind cache simulation (slow: use a small GRAPH)
	OMP_NUM_THREADS=1 valgrind --tool=cachegrind --cache-sim=yes \
		--cachegrind-out-file=$(PROF_DIR)/cachegrind.out $(BIN) $(VARIANT) $(ORIENT) $(GRAPH)

cachegrind-report: ## Annotate results/profiling/cachegrind.out per function
	cg_annotate $(PROF_DIR)/cachegrind.out

# --------------------------------------------------------------------- misc
clean: ## Remove build/ and bin/
	rm -rf build bin

distclean: clean ## clean + profiling output
	rm -rf $(PROF_DIR)

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | \
	    awk 'BEGIN{FS=":.*## "}{printf "  %-18s %s\n", $$1, $$2}'

print-flags:
	@printf '%s\n' 'CC=$(CC)' 'CPPFLAGS=$(CPPFLAGS)' 'CFLAGS=$(CFLAGS)'
	@$(CC) --version | head -n1 | sed 's/^/compiler_version=/'
