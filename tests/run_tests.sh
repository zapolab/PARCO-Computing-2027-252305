#!/bin/bash
# Usage (from repo root): tests/run_tests.sh [binary]      (default: bin/release/tc)
BIN=${1:-bin/release/tc}
fail=0
while read -r name expected; do
    [[ -z $name || $name == \#* ]] && continue
    for variant in 0 1; do
        out=$("$BIN" "$variant" "tests/graphs/$name" 2>&1)
        got=$(sed -n 's/.*triangles=\([0-9][0-9]*\).*/\1/p' <<<"$out")
        if [[ "$got" == "$expected" ]]; then
            echo "PASS  $name variant=$variant ($got)"
        else
            echo "FAIL  $name variant=$variant (expected $expected, got ${got:-none})"
            fail=1
        fi
    done
done < tests/expected.txt
exit $fail