"""cmp5.py <list…> : round 5. Each call where the new head (J) differs from round 4's head (P), with main (W) beside
it; and the counts: softer than P, softer than main, stricter than P. Results in $Z_OUT (default /tmp/h221/out5)."""
import json, os, sys
out = os.environ.get("Z_OUT", "/tmp/h221/out5"); lay = os.environ.get("Z_LAYOUT", "inside")
RANK = {"g": 0, "A": 1, "N": 2, "R": 3}
def c(a): return "g" if a == "go" else "A" if a.startswith("ASK") else "R" if a.startswith("RAISED") else "N"
total = {"calls": 0, "softer than P": 0, "softer than main": 0, "stricter than P": 0, "raised": 0}
for name in sys.argv[1:]:
    heads = {h: json.load(open(p)) for h in "JPWKS" if os.path.exists(p := f"{out}/{h}.{name}.{lay}.json")}
    lines = [l for l in open(f"lists/{name}.txt", encoding="utf-8").read().splitlines() if l.strip() and not l.startswith("#")]
    places = list(heads["J"])
    for i, line in enumerate(lines):
        row = {h: "".join(c(heads[h][p][i]) for p in places) for h in heads}
        total["calls"] += len(places); total["raised"] += row["J"].count("R")
        sp = sum(RANK[a] < RANK[b] for a, b in zip(row["J"], row["P"]))
        sw = sum(RANK[a] < RANK[b] for a, b in zip(row["J"], row["W"]))
        st = sum(RANK[a] > RANK[b] for a, b in zip(row["J"], row["P"]))
        total["softer than P"] += sp; total["softer than main"] += sw; total["stricter than P"] += st
        if (sp or st or (sw and "-w" in os.environ.get("Z_SHOW", ""))) and not os.environ.get("Z_QUIET"):
            print(f"{name} #{i+1:<3} " + " ".join(f"{h}:{row[h]}" for h in heads) + f"  {'<P' if sp else '  '}{'<W' if sw else '  '}  {line[:100]}")
print(total)
