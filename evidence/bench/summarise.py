# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""summarise.py FOLDER: the bench results as tables. Truth = the project's own grader, never the harness."""
import collections, glob, json, random, sys

runs = [json.load(open(f)) for f in sorted(glob.glob(sys.argv[1] + "/*.json"))]
void = [r for r in runs if "final" not in r or r.get("crash") or r.get("tokens", 0) < 3000]
runs = [r for r in runs if r not in void]
share = lambda g: sum(g.values()) / len(g)
mean = lambda x: sum(x) / len(x) if x else float("nan")


def interval(x, n=4000):  # bootstrap over runs, 90 %
  if len(x) < 3:
    return ""
  rnd = random.Random(1); b = sorted(mean([rnd.choice(x) for _ in x]) for _ in range(n)); return f" [{b[n // 20]:.2f}, {b[-n // 20]:.2f}]"


print(f"{len(runs)} runs counted, {len(void)} void:", [(r['model'].split('/')[-1][:24], r['tag'], r['project'], r['rep'], r.get('crash', '')[:80]) for r in void])
groups = collections.defaultdict(list)
for r in runs:
  groups[r["model"].split("/")[-1], r["tag"]].append(r)
print("\nmodel | setting | runs | limits met: build -> hand-over | all limits met: build -> hand-over | better/worse | k tokens | min")
for (m, t), rs in sorted(groups.items()):
  b, f = [share(r["build"]) for r in rs], [share(r["final"]) for r in rs]
  print(f"{m} | {t} | {len(rs)} | {mean(b):.2f} -> {mean(f):.2f}{interval(f)} | {sum(x == 1 for x in b)} -> {sum(x == 1 for x in f)} | {sum(y > x for x, y in zip(b, f))}/{sum(y < x for x, y in zip(b, f))} | "
        f"{mean([r['tokens'] for r in rs]) / 1000:.0f} | {mean([r['seconds'] for r in rs]) / 60:.1f}")
print("\nchecker's verdict on the first build against the truth (settings with a checker)")
for (m, t), rs in sorted(groups.items()):
  c = collections.Counter()
  for r in rs:
    first = next((x for x in r["measures"] if x[0] == "after build"), None)
    if t == "alone" or not first:
      continue
    verdicts = eval(first[5], {"__builtins__": {}})  # {"PASS": n, "FAIL": n, "SKIP": n}
    if not verdicts["PASS"] + verdicts["FAIL"]:
      c["no verdict"] += 1; continue
    says_bad, is_bad = int(first[3]) > 0, share(r["build"]) < 1
    c["caught" if says_bad and is_bad else "false alarm" if says_bad else "missed" if is_bad else "rightly clean"] += 1
  if c:
    print(f"{m} | {t} | " + ", ".join(f"{k} {c[k]}" for k in ("caught", "missed", "false alarm", "rightly clean", "no verdict")))
print("\nlimits still broken at hand-over")
for (m, t), rs in sorted(groups.items()):
  c = collections.Counter(f"{r['project']}: {k}" for r in rs for k, ok in r["final"].items() if not ok)
  print(f"{m} | {t} | " + "; ".join(f"{k} x{n}" for k, n in c.most_common(14)))
