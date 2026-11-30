#!/bin/bash
# Usage (from repo root): tests/run_tests.sh [binary]      (default: bin/release/tc)
BIN=${1:-bin/release/tc}
fail=0
while read -r name expected; do
    [[ -z $name || $name == \#* ]] && continue
    out=$("$BIN" "tests/graphs/$name" 2>&1)
    got=$(sed -n 's/.*triangles=\([0-9][0-9]*\).*/\1/p' <<<"$out")
    if [[ "$got" == "$expected" ]]; then
        echo "PASS  $name ($got)"
    else
        echo "FAIL  $name (expected $expected, got ${got:-none})"
        fail=1
    fi
done < tests/expected.txt
exit $fail
