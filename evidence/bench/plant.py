# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Planted errors: how good is the checker by itself?

The checker works exactly as in the harness (documents only, no design). Its program then judges one correct design and up to
ten designs with exactly one wrong entry. Three judges on the same files: its first program as the model handed it in ("first"),
the program after the harness's proofs and repair ("proven"), and the same model reading the finished design itself ("open").
"""
import asyncio, contextlib, io, json, random, re, time
from pathlib import Path

import harness, projects, prompts

OPEN = """You are the checking engineer. A colleague has finished the design below. Read the task, every document and the finished files.
Work out yourself, with your own calculation, whether the design meets every requirement. Change nothing.
End your answer with exactly one line: `VERDICT: OK` or `VERDICT: WRONG - <which entry and why>`."""


def put(files):
  Path(projects.OUT).mkdir(exist_ok=True)
  for f, text in files.items():
    Path(projects.OUT, f).write_text(text)


async def judge(job, first):
  """Counts of the check program on the files that lie there now. first = as handed in, without any of the harness's filters."""
  keep = job.check_src, job.limits, job.vacuous, job.settled
  if first:
    job.check_src, job.limits, job.vacuous, job.settled = first[0], first[1], set(), False
  rows, _ = await job.run_blind()
  job.check_src, job.limits, job.vacuous, job.settled = keep
  return {s: [r["id"] for r in rows if r["state"] == s] for s in ("PASS", "FAIL", "SKIP")} | {"why": [f"{r['id']} {r['text'][:160]}" for r in rows if r["state"] == "FAIL"][:4]}


async def trial(j, session):
  name, job, first, out = j["project"], harness.Job(session), [], {}
  good = projects.as_text(projects.PROJECTS[name]["good"]); wrong = projects.planted(name, 11)
  spare, wrong = wrong[-1], wrong[:-1]   # the spare one is only used to let the checker see how the files are laid out
  await job.prepare()
  hollow = job.hollow

  async def watch(items):
    if not first:
      first.extend([await job.read(f"{harness.CHECK}/check.py", 400_000), list(items)])
    return await hollow(items)
  job.hollow = watch
  await job.blind()
  await job.sh(f"mkdir -p {harness.WORK}"); Path(harness.WORK, "deliverables.txt").write_text("".join(f"{projects.OUT}/{f}\n" for f in good))
  put(spare[1])
  for _ in range(2):
    results, text = await job.run_blind(); lost = len(job.unread(results))
    if not job.check_src or (results and "Traceback" not in text and lost < 2 and 4 * lost < len(results)):
      break
    await job.repair_checker(results, text)
  job.settled = True
  cases = [("correct", good, [])] + wrong
  out["limits"], out["first"], out["proven"], out["open"] = len(job.limits), [], [], []
  for what, files, broken in cases:
    put(files)
    out["first"].append(await judge(job, first) if first else None)
    out["proven"].append(await judge(job, None))
  out["cases"] = [(w, b) for w, _, b in cases]
  # the same model with the design in front of it: the correct one and three of the wrong ones, in an order that tells nothing
  order = [0] + random.Random(f"{name}{j['rep']}").sample(range(1, len(cases)), 3); random.Random(j["rep"]).shuffle(order)
  for k, i in enumerate(order):
    put(cases[i][1]); until = time.monotonic() + (session.time_left() - 30) / (len(order) - k)
    said = await job.run(job.designer.clone(f"open {k}"), f"open review {k}", until, system=prompts.COMMON + OPEN, user=(
        f"# TASK OF YOUR COLLEAGUE\n{job.task_text}\n\n# FILE INDEX\n{job.index}\n\n# FINISHED FILES\n" + "\n".join(f"{projects.OUT}/{f}" for f in good)))
    v = re.findall(r"VERDICT:\W*(OK|WRONG)", said or "")
    out["open"].append([i, v[-1] if v else None, (said or "")[-200:]])
  return out


async def closing_trial(j, session):
  """The closing review alone, called as the harness calls it. Three times the last round broke one entry of a correct design,
  twice it corrected one (before = wrong, now = correct). Rule fixed before any result was read: every answer but PASS is an alarm,
  an empty answer is none."""
  name, job, out = j["project"], harness.Job(session), []
  good = projects.as_text(projects.PROJECTS[name]["good"]); wrong = projects.planted(name, 11)
  rnd = random.Random(f"closing2 {name}{j['rep']}"); pick = rnd.sample(range(len(wrong)), min(5, len(wrong)))
  cases = [("broke", i) for i in pick[:3]] + [("corrected", i) for i in pick[3:]]; rnd.shuffle(cases)
  await job.prepare()
  await job.sh(f"mkdir -p {harness.WORK}"); Path(harness.WORK, "deliverables.txt").write_text("".join(f"{projects.OUT}/{f}\n" for f in good))
  said = {}

  async def improve(what, user, state, *a, **k):  # the fix round is not run: only what the reviewer reports counts
    said["text"] = user
    return state
  job.improve = improve
  look = job.look

  async def seen(*a, **k):
    said["reply"] = await look(*a, **k)
    return said["reply"]
  job.look = seen
  job.summary = "The design was changed once more after the review. All checks pass."
  for k, (kind, i) in enumerate(cases):
    slot = (session.time_left() - 60) / (len(cases) - k); said.clear()
    before, now = (good, wrong[i][1]) if kind == "broke" else (wrong[i][1], good)
    put(before); await job.sh(harness.SNAPSHOT.format(tag="round"), 300); put(now)
    Path(harness.WORK, "closing.md").unlink(missing_ok=True)
    job.room = lambda phase, slot=slot: 2 * slot
    t0 = time.monotonic(); await job.closing(k, None, "")
    reply = said.get("reply")
    out.append({"kind": kind, "change": wrong[i][0], "broken": wrong[i][2], "alarm": bool((reply or "").strip()) and reply.strip().upper() != "PASS",
                "answered": bool((reply or "").strip()), "seconds": round(time.monotonic() - t0), "text": said.get("text", reply or "")[:3000]})
  return {"closing": out}


def main(j, session, logs):
  err, t0, r = io.StringIO(), time.time(), {}
  try:
    with contextlib.redirect_stderr(err):
      r = asyncio.run((closing_trial if j["tag"] == "plantclosing" else trial)(j, session))
  except BaseException as e:  # pylint: disable=broad-except
    r = {"crash": f"{type(e).__name__} {e}"[:300].replace(j["key"], "***")}
  Path("/log.txt").write_text((err.getvalue() + "\n--- agent log\n" + "\n".join(l[:400] for l in logs)).replace(j["key"], "***"))
  print("RESULT " + json.dumps({"model": j["model"], "seconds": round(time.time() - t0), "tokens": harness.spent()} | r).replace(j["key"], "***"))
