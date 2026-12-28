# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""summarise_plant.py FOLDER: how many planted errors does each judge catch, and how often does it reject the correct design?

A program catches an error when a limit fails that does not fail on the correct design. "rejects": any FAIL at all.
No verdict = nothing caught, for every judge (until 2026-12-27 unanswered questions to the reader were left out by mistake).
Rules fixed before the results were read. Intervals: 95 %, bootstrap over runs (the errors of one run share one program).
"""
import collections, glob, json, random, sys

runs = [r for r in (json.load(open(f)) for f in sorted(glob.glob(sys.argv[1] + "/*.json"))) if r.get("cases")]
lost = len(glob.glob(sys.argv[1] + "/*.json")) - len(runs)
print(f"{len(runs)} runs, {lost} without result")
by = collections.defaultdict(lambda: collections.defaultdict(list))
missed = collections.Counter(); why = []
same = collections.defaultdict(lambda: [0, 0])
for r in runs:
  m = r["model"].split("/")[-1][:26]
  for arm in ("first", "proven"):
    v = r[arm]; ok = v[0] if v else None
    ready = bool(ok) and bool(ok["PASS"] or ok["FAIL"])
    row = {"ready": ready, "false": ready and bool(ok["FAIL"]), "caught": 0, "rejected": 0, "n": len(v) - 1}
    for c, x in zip(r["cases"][1:], v[1:]):
      new = set(x["FAIL"]) - set(ok["FAIL"]) if ready and x else set()
      row["caught"] += bool(new); row["rejected"] += bool(x and x["FAIL"])
      if arm == "proven" and ready and not new:
        missed[r["project"] + ": " + c[0].split(" ", 1)[1][:44]] += 1
    if arm == "proven" and row["false"]:
      why.append((m[:18], r["project"], r["rep"], ok.get("why", ok["FAIL"])[:2]))
    by[m][arm].append(row)
  o = {i: v for i, v, _ in r["open"]}; said = {i: v for i, v in o.items() if v}
  by[m]["open"].append({"ready": bool(said), "false": o.get(0) == "WRONG", "zero": o.get(0) is not None, "caught": sum(v == "WRONG" for i, v in said.items() if i), "n": sum(1 for i in o if i), "answered": sum(1 for i in said if i)})
  # the reader saw three wrong copies per run: the program's result on exactly these
  for arm in ("first", "proven"):
    v = r[arm]; ok = v[0] if v else None
    for i in (i for i in o if i):
      same[m, arm][1] += 1
      same[m, arm][0] += bool(ok and (ok["PASS"] or ok["FAIL"]) and v[i] and set(v[i]["FAIL"]) - set(ok["FAIL"]))


def ci(rows, f, k=4000):
  rnd = random.Random(1); s = sorted(x for x in (f([rnd.choice(rows) for _ in rows]) for _ in range(k)) if x is not None)
  return f"{100 * f(rows):.0f} % [{100 * s[len(s) // 40]:.0f}, {100 * s[-len(s) // 40 - 1]:.0f}]" if s and f(rows) is not None else "-"


rate = lambda rows: sum(x["caught"] for x in rows) / sum(x["n"] for x in rows) if sum(x["n"] for x in rows) else None
for m, arms in by.items():
  for arm, rows in arms.items():
    good = [x for x in rows if x["ready"]]; seen = [x for x in rows if x.get("zero", x["ready"])]
    print(f"{m:26s} {arm:7s} gives a verdict in {len(good)}/{len(rows)} runs | errors caught, all runs {ci(rows, rate)}, runs with a verdict {ci(good, rate) if good else '-'} ({sum(x['caught'] for x in good)}/{sum(x['n'] for x in good)})"
          f" | correct design rejected {sum(x['false'] for x in seen)}/{len(seen)}")
print("\non the wrong copies that the reader saw too:", {f"{m} {arm}": f"{a}/{b}" for (m, arm), (a, b) in same.items()})
print("\nmost often missed by the proven program:", missed.most_common(12))
print("\nfalse alarms of the proven program:"); [print(" ", w) for w in why]
