#!/bin/bash
# time.sh <lines> <size> [limit] : the seconds each crafted line of lists/<lines>.tsv takes through the whole guard,
# at about <size> characters, per head (HEADS, default "J W K"); a call is stopped after [limit] seconds (30).
# Run it under `ulimit -v 6000000`: the chain of shells takes memory by the gigabyte.
HERE=$(cd "$(dirname "$0")" && pwd); WT=${Z_WT:-/tmp/wt}; OUT=${Z_OUT:-/tmp/h221/out}; PY=${Z_PY:-$(cat /tmp/py221)}
name=$1; size=$2; limit=${3:-30}; mkdir -p "$OUT" /tmp/bt
for head in ${HEADS:-J W K}; do
  cp "$HERE/harness.py" "$WT/$head/joybot-engine/tests/test_zz221.py"
  cp "$HERE/harness_time.py" "$WT/$head/joybot-engine/tests/test_zz221_time.py"
  (cd "$WT/$head" && Z_LINES="$HERE/lists/$name.tsv" Z_SIZE=$size Z_LIMIT=$limit Z_LAYOUT=inside Z_OUT="$OUT/$head.$name.$size.json" \
    HERMES_HOME=${HERMES_HOME:-/tmp/hh} "$PY" -m pytest joybot-engine/tests/test_zz221_time.py -q -p no:cacheprovider --basetemp=/tmp/bt/t-$head-$name 2>&1 | tail -1)
  rm -f "$WT/$head/joybot-engine/tests/test_zz221.py" "$WT/$head/joybot-engine/tests/test_zz221_time.py"
done
python3 - "$OUT" "$name" "$size" <<'PYEOF'
import json, os, sys
out, name, size = sys.argv[1:4]
R = {h: json.load(open(p)) for h in "JPWK" if os.path.exists(p := f"{out}/{h}.{name}.{size}.json")}
first = list(R)[0]
print(f"{'line':<18}{'chars':>8}  " + "  ".join(f"{h:>7}" for h in R) + "   verdict on " + first)
for key in R[first]:
    print(f"{key:<18}{R[first][key][1]:>8}  " + "  ".join(f"{R[h].get(key, ['-'])[0]:>7}" for h in R) + "   " + R[first][key][2][:50])
PYEOF
