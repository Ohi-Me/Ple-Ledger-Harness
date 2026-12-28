# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""run_all.py REQUEST.json OUTDIR: every project x model x setting x repeat, each in a fresh container, a few side by side."""
import concurrent.futures as cf, json, os, subprocess, sys, time
from pathlib import Path

req, out = json.load(open(sys.argv[1])), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
stop = time.time() + req.get("total_minutes", 300) * 60
jobs = [dict(project=p, model=m, tag=t, env=e, rep=r, minutes=req["minutes"], base_url=req["base_url"], key=os.environ["MODEL_API_KEY"])
        for r in range(req["repeats"]) for m in req["models"] for p in req["projects"] for t, e in req["settings"].items()]


def run(j):
  name = f"{j['model'].split('/')[-1]}__{j['tag']}__{j['project']}__{j['rep']}"
  if time.time() > stop - j["minutes"] * 60:
    return
  box = "b" + str(abs(hash(name)))
  try:
    p = subprocess.run(["docker", "run", "-i", "--name", box, "--memory", "2g", "bench"], input=json.dumps(j), capture_output=True, text=True, timeout=j["minutes"] * 60 + 300)
    line = next((l[7:] for l in p.stdout.splitlines() if l.startswith("RESULT ")), None)
    r = json.loads(line) if line else {"crash": (p.stderr or p.stdout)[-600:].replace(j["key"], "***")}
  except subprocess.TimeoutExpired:
    r = {"crash": "container timeout"}
  r |= {"project": j["project"], "model": j["model"], "tag": j["tag"], "rep": j["rep"]}
  (out / f"{name}.json").write_text(json.dumps(r))
  subprocess.run(["docker", "cp", f"{box}:/log.txt", str(out / f"{name}.log")], capture_output=True)
  subprocess.run(["docker", "rm", "-f", box], capture_output=True)
  n = lambda d: f"{sum(d.values())}/{len(d)}" if d else "-"
  print(time.strftime("%H:%M"), name, "build", n(r.get("build")), "final", n(r.get("final")), r.get("seconds"), "s", r.get("tokens"), "tokens", r.get("crash", "")[-200:], flush=True)


with cf.ThreadPoolExecutor(req.get("parallel", 4)) as pool:
  list(pool.map(run, jobs))
