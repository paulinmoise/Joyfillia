"""why.py <list> <layout> <head> <number…> : the guard's own words for those calls, at each of the 7 places."""
import json, os, sys
out = os.environ.get("Z_OUT", "/tmp/h221/out")
name, layout, head = sys.argv[1:4]
got = json.load(open(f"{out}/{head}.{name}.{layout}.json"))
for number in map(int, sys.argv[4:]):
    print(f"#{number}")
    for place, answers in got.items():
        print(f"  {place:18} {answers[number - 1]}")
