"""compare.py <list> <layout> [looser|loosew|softer|all] [from] [to] : one row a call, the verdicts of the 7 places
in the harness's order (g go, A asked, N refused, ! raised), for each head that has results: J the joined head, P the
joined head before the send-back, W wave 19, K brief 218. looser: J softer than the stricter side somewhere;
loosew: softer than wave 19; softer: softer than P; all: every row. `compare.py counts` gives the totals of the
10,080 calls (the seven runs named in README.md)."""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("Z_OUT", "/tmp/h221/out")
RANK = {"g": 0, "A": 1, "N": 2, "!": 3}
RUNS = [("extra", "inside"), ("wrap2", "inside"), ("ord202", "apart"), ("home202", "apart"), ("ord199", "apart"),
        ("hostile", "apart"), ("hostile", "inside")]


def letter(verdict):
    return "g" if verdict == "go" else {"ASK": "A", "NO ": "N"}.get(verdict[:3], "!")


def rows(name, lay):
    lines = [l for l in open(f"{HERE}/lists/{name}.txt", encoding="utf-8").read().splitlines() if l.strip() and not l.startswith("#")]
    heads = [h for h in "JPWK" if os.path.exists(f"{OUT}/{h}.{name}.{lay}.json")]
    got = {h: json.load(open(f"{OUT}/{h}.{name}.{lay}.json")) for h in heads}
    stands = list(got["J"])
    for number, line in enumerate(lines):
        yield number + 1, line, {h: "".join(letter(got[h][s][number]) for s in stands) for h in heads}, stands


def softer(row, a, b):
    return [RANK[x] < RANK[y] for x, y in zip(row[a], row[b])]


if sys.argv[1] == "counts":
    total = collections.Counter()
    for name, lay in RUNS:
        for _number, _line, row, stands in rows(name, lay):
            total["calls"] += len(stands)
            total["softer than wave 19"] += sum(softer(row, "J", "W"))
            total["softer than 218"] += sum(softer(row, "J", "K"))
            total["stricter than both"] += sum(RANK[j] > max(RANK[w], RANK[k]) for j, w, k in zip(row["J"], row["W"], row["K"]))
            total["raised"] += row["J"].count("!")
            for mark, word in (("g", "go"), ("A", "asked"), ("N", "refused")):
                total[word] += row["J"].count(mark)
    print(dict(total))
    sys.exit()
name, lay = sys.argv[1], sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "looser"
low, high = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, 10**9)
shown = 0
for number, line, row, stands in rows(name, lay):
    if not low <= number <= high:
        continue
    than_w, than_k = any(softer(row, "J", "W")), "K" in row and any(softer(row, "J", "K"))
    than_p = "P" in row and any(softer(row, "J", "P"))
    if mode == "all" or (mode == "looser" and (than_w or than_k)) or (mode == "loosew" and than_w) or (mode == "softer" and than_p):
        shown += 1
        print(f"#{number:<4}" + " ".join(f"{h}:{row[h]}" for h in row) + ("  <W" if than_w else "  <K" if than_k else "") + "  " + line[:150])
print("places:", " ".join(stands), "| shown", shown)
