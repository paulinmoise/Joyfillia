#!/bin/bash
# run.sh <list> [layout] : every call of lists/<list>.txt through the whole guard (guard.before_tool) on each head,
# from 7 places, one head at a time. layout: apart (the data folder beside the home) or inside (under it).
# Heads are worktrees $Z_WT/<letter>; HEADS picks them (default "J W K"). Results: $Z_OUT/<head>.<list>.<layout>.json
HERE=$(cd "$(dirname "$0")" && pwd); WT=${Z_WT:-/tmp/wt}; OUT=${Z_OUT:-/tmp/h221/out}; PY=${Z_PY:-$(cat /tmp/py221)}
name=$1; lay=${2:-apart}; mkdir -p "$OUT" /tmp/bt
for head in ${HEADS:-J W K}; do
  rm -rf "${HERMES_HOME:-/tmp/hh}/joybot"  # a store left by the head before makes the next head's tests answer 503
  cp "$HERE/harness.py" "$WT/$head/joybot-engine/tests/test_zz221.py"
  (cd "$WT/$head" && Z_CORPUS="$HERE/lists/$name.txt" Z_LAYOUT=$lay Z_OUT="$OUT/$head.$name.$lay.json" HERMES_HOME=${HERMES_HOME:-/tmp/hh} \
    "$PY" -m pytest joybot-engine/tests/test_zz221.py -q -p no:cacheprovider --basetemp=/tmp/bt/z-$head-$name-$lay 2>&1 | tail -1)
  rm -f "$WT/$head/joybot-engine/tests/test_zz221.py"
done
