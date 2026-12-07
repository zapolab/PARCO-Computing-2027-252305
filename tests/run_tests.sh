#!/bin/bash
# Usage (from repo root): tests/run_tests.sh [binary]      (default: bin/release/tc)
BIN=${1:-bin/release/tc}
fail=0
while read -r name expected; do
    [[ -z $name || $name == \#* ]] && continue
    for variant in 0 1; do
      for orient in 0 1; do
        out=$("$BIN" "$variant" "$orient" "tests/graphs/$name" 2>&1)
        got=$(sed -n 's/.*triangles=\([0-9][0-9]*\).*/\1/p' <<<"$out")
        if [[ "$got" == "$expected" ]]; then
            echo "PASS  $name variant=$variant orient=$orient ($got)"
        else
            echo "FAIL  $name variant=$variant orient=$orient (expected $expected, got ${got:-none})"
            fail=1
        fi
      done
    done
done < tests/expected.txt

stats_out=$("$BIN" 0 0 tests/graphs/small.txt 2>&1)
got_stats=$(sed -n 's/.*d_avg=\([^ ]*\) d_max=\([0-9][0-9]*\) d_99=\([0-9][0-9]*\).*/\1 \2 \3/p' <<<"$stats_out")
if [[ "$got_stats" == "2.666667 4 4" ]]; then
    echo "PASS  small degree statistics ($got_stats)"
else
    echo "FAIL  small degree statistics (expected 2.666667 4 4, got ${got_stats:-none})"
    fail=1
fi

exit $fail