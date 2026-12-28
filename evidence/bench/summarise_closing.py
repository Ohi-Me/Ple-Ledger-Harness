# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""summarise_closing.py FOLDER: how often does the closing review report a change that broke the design, and one that corrected it?

Rule fixed before the results were read: every answer but PASS is an alarm, no answer is none. Runs that crashed are listed, not counted.
Intervals: 95 %, bootstrap over runs."""
import collections, glob, json, random, sys

by, lost = collections.defaultdict(list), []
for f in sorted(glob.glob(sys.argv[1] + "/*__*.json")):
  r = json.load(open(f, encoding="utf-8"))
  if r.get("closing"):
    by[r["model"].split("/")[-1]].append(r)
  else:
    lost.append((f.replace("\\", "/").split("/")[-1], r.get("crash")))
print("without result:", lost)


def share(runs, kind, key="alarm"):
  c = [x[key] for r in runs for x in r["closing"] if x["kind"] == kind]
  return sum(c), len(c)


for m, runs in by.items():
  print(f"\n{m}: {len(runs)} runs, {sum(r['tokens'] for r in runs) / sum(len(r['closing']) for r in runs) / 1e6:.3f} M tokens per review")
  for kind in ("broke", "corrected"):
    a, n = share(runs, kind); q, _ = share(runs, kind, "answered"); rnd = random.Random(1)
    s = sorted((lambda t: t[0] / t[1])(share([rnd.choice(runs) for _ in runs], kind)) for _ in range(4000))
    print(f"  {kind:9s} reported {a}/{n} = {100 * a / n:.0f} % [{100 * s[100]:.0f}, {100 * s[-101]:.0f}], answered {q}/{n}")
  for r in runs:
    for x in r["closing"]:
      if x["alarm"] != (x["kind"] == "broke"):
        print("   wrong:", r["project"], r["rep"], x["kind"], "|", x["change"], "| answered", x["answered"], x["seconds"], "s |", " ".join(x["text"].split())[90:330])
