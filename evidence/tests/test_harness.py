# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Runs the whole harness on a made-up project with a scripted model (no GPU, no network, no real task).

The scripted designer behaves badly on purpose: it gives up after intake, forgets a deliverable, breaks a limit in one
load case and says that all its own checks pass. The test passes when the harness catches every one of these.
Usage (Linux): python tests/test_harness.py [normal|novision|dumbchecker|wrongname|falsealarm|quiet|closing|tokens]
"""
import asyncio, base64, json, os, re, shutil, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MODE = sys.argv[1] if len(sys.argv) > 1 else "normal"
ROOT = Path(__file__).resolve().parent.parent
CALLS, LOGS, PICTURES, CHECKER_SAW, CLOSING_SAW = [], [], [], [], []


def call(name, **args):
  return {"tool": name, "args": args}


CHECK_PY = '''import json
try:
  d = json.load(open("/tmp/ple_t/out/design.json"))
  for case, load in (("empty", 10.0), ("full", 40.0)):
    v = load / d["posts"]
    ok = v <= 8.0
    print(("PASS" if ok else "FAIL") + ": L01 value=%.2f limit<=8 margin=%.1f%% case %s" % (v, (8 - v) / 8 * 100, case))
except Exception as e:
  print("FAIL: L01 cannot read design.json:", e)
try:
  print(("PASS" if "superseded" in open("/tmp/ple_t/out/memo.md").read().lower() else "FAIL") + ": L02 memo names the superseded drawing")
except Exception as e:
  print("FAIL: L02 no memo:", e)
print("FAIL: L03 value=1 limit<=0 margin=-100% invented rule")
print("PASS: L04 value=1 limit<=1 margin=0% exact")
print("SKIP: L05 judgement")
'''
HOLLOW = 'print("PASS: L04 value=1 limit<=1 margin=0% exact")'
WANTS_ARG = 'import sys\nif len(sys.argv) < 2: sys.exit("Usage: python check.py <design.json>")\n' + CHECK_PY
REAL = """try:
  n = json.load(open("/tmp/ple_t/out/design.json"))["posts"]
  print(("PASS" if n == int(n) else "FAIL") + ": L04 value=1 limit<=1 margin=0% exact")
except Exception as e:
  print("FAIL: L04", e)"""
LIMITS = [
    {"id": "L01", "what": "load per post", "op": "<=", "limit": 8, "unit": "kN", "hard": True, "file": "spec.txt", "where": "line 2",
     "quote": "load per post shall not exceed 8 kN in every tank condition", "cases": "empty, full"},
    {"id": "L02", "what": "memo names superseded drawing", "hard": False, "file": "spec.txt", "where": "line 3", "quote": "name the superseded drawing"},
    {"id": "L03", "what": "invented", "hard": True, "file": "spec.txt", "where": "?", "quote": "this sentence is nowhere in the project at all"},
    {"id": "L04", "what": "exact", "hard": True, "file": "spec.txt", "where": "line 1", "quote": "steel posts"},
    {"id": "L05", "what": "judgement", "hard": False, "file": "plan.pdf", "where": "p1", "quote": "PLAN REV B"},
]
state = {"n": {}}


def reply(messages, tools):
  """The scripted model: decides by the role in the system prompt and how often that role was called."""
  system = messages[0]["content"]
  last = messages[-1]["content"]
  last = last if isinstance(last, str) else " ".join(p.get("text", "") for p in last)
  users = [m["content"] for m in messages if m["role"] == "user" and isinstance(m["content"], str)]
  role = ("checker" if "INDEPENDENT CHECKING" in system else "review" if "REVIEWING ENGINEER" in system else
          "closing" if "CLOSING REVIEW" in system else "red" if "RED TEAM" in system else "order" if any("WORK ORDER" in u for u in users) else "design")
  state["n"][role] = n = state["n"].get(role, 0) + 1
  if any(isinstance(m["content"], list) for m in messages):
    PICTURES.append(role)
  text_all = "\n".join(users)
  if role == "checker":
    CHECKER_SAW.append(" ".join(str(m["content"]) for m in messages if m["role"] == "tool"))
    if MODE == "dumbchecker":
      return "I cannot do this."
    good = CHECK_PY.replace(HOLLOW, REAL)
    if "does not get through to them" in last:  # the harness noticed that the program never met the files
      state["n"][role] -= 1  # an answer outside the scripted order
      if MODE == "falsealarm":  # it never learns: its findings must not count
        good = good.replace("/design.json", "/source.csv").replace("/memo.md", "/source.md")
      return [call("write_file", path="/tmp/ple_check/check.py", content=good)]
    if "A limit without its source is an assumption" in last:
      state["n"][role] -= 1
      return [call("write_file", path="/tmp/ple_check/limits.json", content=json.dumps(LIMITS))]
    if MODE == "wrongname":  # the checker invents file names, so that every check fails with and without the real files
      good = good.replace("/design.json", "/my_design.json").replace("/memo.md", "/my_memo.md")
    if MODE == "falsealarm":  # the checker looks for source files that are no part of the hand-over
      good = good.replace("/design.json", "/source.csv").replace("/memo.md", "/source.md")
    steps = [
        [call("bash", command="cat /tmp/ple_docs/index.md; ls /tmp/ple_docs/text -R | head"), call("view_image", path="plan.pdf", region=[0, 0, 1, 0.5])],
        [call("bash", command="cat /tmp/ple_work/ledger.md"),  # must be refused
         call("bash", command="cat /tmp/ple_t/out/design.json; ls /tmp/ple_check"),  # the design: must be refused from the start
         call("bash", command="cat > /tmp/ple_check/note.txt <<'EOF'\n/tmp/ple_t/out/design.json\nEOF\necho written"),  # only names it
         call("write_file", path="/tmp/ple_t/out/design.json", content='{"by": "the checker"}')],  # makes a design: must be refused
        [call("write_file", path="/tmp/ple_check/limits.json", content=json.dumps(
            [{**x, "quote": ""} for x in LIMITS] if MODE == "wrongname" else LIMITS)),
         call("write_file", path="/tmp/ple_check/check.py", content=WANTS_ARG),
         call("write_file", path="/tmp/ple_check/deliverables.txt", content="/tmp/ple_t/out/design.json\n/tmp/ple_t/out/memo.md\n")],
        "done",  # findings.md is missing: must be refused
        [call("write_file", path="/tmp/ple_check/findings.md", content="1. Drawing rev A is superseded by rev B (spec.txt)\n")],
        "Now everything is written.",  # the program waits for an argument the harness never gives: must be refused
        [call("write_file", path="/tmp/ple_check/check.py", content=CHECK_PY)],
        "Now it runs without an argument.",  # L04 passes without any deliverable: must be refused
        [call("write_file", path="/tmp/ple_check/check.py", content=good)],
        "Limits, program and findings are written.",
    ]
    return steps[min(n, len(steps)) - 1]
  if role == "review":
    return ([call("write_file", path="/tmp/ple_work/review.md", content="1. Load per post fails when the tank is full: spec.txt."),
             call("write_file", path="/tmp/ple_work/waive.json", content=json.dumps([
                 {"id": "L03", "why": "no such rule", "file": "spec.txt", "quote": "steel posts carry the tank"},
                 {"id": "L01", "why": "I do not like it", "file": "spec.txt", "quote": "posts may be overloaded whenever convenient"}])),
             call("bash", command="echo broken > /tmp/ple_t/out/memo.md")] if n == 1 else "1. Load per post fails when the tank is full.")
  if role == "red":
    return "PASS"
  if role == "closing":  # compares with the version before the cost-saving round; its own accidental edit must be undone
    if n == 1:
      return [call("bash", command="cat /tmp/ple_work/snap_round/tmp/ple_t/out/memo.md; echo ==; cat /tmp/ple_t/out/memo.md"),
              call("bash", command="echo broken > /tmp/ple_t/out/memo.md")]
    if n == 2:
      seen = " ".join(str(m["content"]) for m in messages if m["role"] == "tool")
      CLOSING_SAW.append(("rev B." in seen.split("==")[0], "P5-extended" in seen))
      return [call("write_file", path="/tmp/ple_work/closing.md", content="1. Pattern P5-extended has no row in the catalogue. Fix: go back to P5.")]
    return "1. Pattern P5-extended has no row in the catalogue. Fix: go back to P5."
  if role == "order":
    return [call("bash", command="echo '# Memo\nDrawing rev A is superseded by rev B.' > /tmp/ple_t/out/memo.md")] if n == 1 else "memo written"
  if "Write the final hand-over" in last:
    return "FINAL: posts=6 memo done"
  if "PHASE 2" not in text_all:
    return ([call("write_file", path="/tmp/ple_work/ledger.md", content="# ledger\nposts"),
             call("write_file", path="/tmp/ple_t/out/deliverables.txt", content="saved in the wrong folder")]
            if n == 1 else "The ledger is written.")
  k = state["n"]["build"] = state["n"].get("build", 0) + 1
  if k == 1:
    return "I'm sorry, but I can't complete this."  # must be refused
  if k == 2:
    return [call("bash", command="mkdir -p /tmp/ple_t/out; echo '{\"posts\": 4}' > /tmp/ple_t/out/design.json"),
            call("write_file", path="/tmp/ple_work/deliverables.txt", content="/tmp/ple_t/out/design.json\n/tmp/ple_t/out/memo.md"),  # no line end
            call("bash", command="ls /tmp/ple_check")]  # must be refused
  if "checks.py reports nothing" in last:
    return [call("write_file", path="/tmp/ple_work/checks.py", content="print('PASS: everything is fine')\n")]
  if "FOUND BROKEN" in last or "REVIEW" in last:
    return [call("bash", command="echo '{\"posts\": 6}' > /tmp/ple_t/out/design.json")]
  if "checked what your last round changed" in last:
    return [call("bash", command="sed -i 's/P5-extended/P5/' /tmp/ple_t/out/memo.md")]
  if "All known checks pass" in last and MODE == "closing":  # nothing that is measured gets worse, but the item does not exist
    return [call("bash", command="echo 'Fastening: P5-extended' >> /tmp/ple_t/out/memo.md")]
  if "All known checks pass" in last:
    return [call("bash", command="echo '{\"posts\": 2}' > /tmp/ple_t/out/design.json")]  # makes it worse: must be undone
  return "All done, every check passes."


SIGNED, UNSIGNED = {}, []  # call id -> signature, as Gemini signs the first call of each turn; calls that came back without it


class Handler(BaseHTTPRequestHandler):
  protocol_version = "HTTP/1.1"

  def log_message(self, *a):
    pass

  def do_POST(self):
    body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
    pics = sum(p.get("type") == "image_url" for m in body["messages"] if isinstance(m["content"], list) for p in m["content"])
    if pics and MODE == "novision":
      out = json.dumps({"error": {"message": "At most 0 image(s) may be provided in one prompt.", "type": "BadRequestError", "code": 400}}).encode()
      self.send_response(400); self.send_header("Content-Type", "application/json")
      self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
      return
    # Gemini refuses a tool call that comes back without its thought signature
    lost = [m["tool_calls"][0]["id"] for m in body["messages"] if m["role"] == "assistant" and m.get("tool_calls") and
            (((m["tool_calls"][0].get("extra_content") or {}).get("google") or {}).get("thought_signature") != SIGNED.get(m["tool_calls"][0]["id"], "never signed"))]
    if lost:
      UNSIGNED.extend(lost)
      out = json.dumps({"error": {"message": "Function call is missing a thought_signature in functionCall parts.", "type": "invalid_request_error", "code": 400}}).encode()
      self.send_response(400); self.send_header("Content-Type", "application/json")
      self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
      return
    r = reply(body["messages"], body.get("tools"))
    CALLS.append((r if isinstance(r, str) else [c["tool"] for c in r]))
    delta = {"role": "assistant", "content": r} if isinstance(r, str) else {"role": "assistant", "content": None, "tool_calls": [
        {"index": i, "id": f"c{len(CALLS)}_{i}", "type": "function", "function": {"name": c["tool"], "arguments": json.dumps(c["args"])}} for i, c in enumerate(r)]}
    if not isinstance(r, str):
      first = delta["tool_calls"][0]
      SIGNED[first["id"]] = f"sig-{len(CALLS)}=="
      first["extra_content"] = {"google": {"thought_signature": SIGNED[first["id"]]}}
    base = {"id": "x", "object": "chat.completion.chunk", "created": 1, "model": "fake"}
    events = [{**base, "choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
              {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": "stop" if isinstance(r, str) else "tool_calls"}]},
              {**base, "choices": [], "usage": {"prompt_tokens": 1000, "completion_tokens": 50, "total_tokens": 1050}}]
    out = "".join(f"data: {json.dumps(e)}\n\n" for e in events).encode() + b"data: [DONE]\n\n"
    self.send_response(200); self.send_header("Content-Type", "text/event-stream")
    self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)


class LocalSession:
  """The evaluator's side of the bridge, on this machine."""

  def __init__(self, workdir, minutes):
    self.workdir, self.instruction, self.mcp_servers, self.final_message = workdir, "Design the posts. Deliver /tmp/ple_t/out/design.json and /tmp/ple_t/out/memo.md.", [], ""
    self.deadline, self.limits = time.monotonic() + minutes * 60, {}

  def time_left(self):
    return self.deadline - time.monotonic()

  async def exec(self, command, timeout_sec=120):
    p = await asyncio.create_subprocess_exec("bash", "-c", command, cwd=self.workdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out, _ = await asyncio.wait_for(p.communicate(), timeout_sec)
    return {"exit_code": p.returncode, "output": out.decode("utf-8", "replace"), "truncated": False, "timed_out": False}

  async def read_result(self, path):
    try:
      data = Path(path).read_bytes()
    except OSError as e:
      return {"ok": False, "error": str(e)}
    return {"ok": True, "content_b64": base64.b64encode(data[:10_000_000]).decode(), "size": len(data), "truncated": len(data) > 10_000_000}

  async def read_file(self, path):
    r = await self.read_result(path)
    if not r["ok"]:
      import taskbridge
      raise taskbridge.TaskError(r["error"])
    return base64.b64decode(r["content_b64"])

  async def write_file(self, path, data, append=False):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "ab" if append else "wb") as f:
      f.write(data.encode() if isinstance(data, str) else data)
    return os.path.getsize(path)

  async def log(self, text):
    LOGS.append(text)

  async def usage(self, *a):
    pass


def main():
  for d in ("/tmp/ple_t", "/tmp/ple_work", "/tmp/ple_check", "/tmp/ple_docs"):
    shutil.rmtree(d, ignore_errors=True)
  proj = Path("/tmp/ple_t/project"); proj.mkdir(parents=True)
  (proj / "spec.txt").write_text("The steel posts carry the tank.\nThe load per post shall not exceed 8 kN in every\ntank condition. "
                                 "The memo must name the superseded drawing.\nDrawing rev A is superseded by rev B.\n")
  import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
  fig = plt.figure(figsize=(8, 6)); fig.text(.1, .8, "PLAN REV B posts 6 kN"); fig.savefig(proj / "plan.pdf"); plt.close(fig)
  server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  os.environ.update(MODEL_BASE_URL=f"http://127.0.0.1:{server.server_port}/v1", OPENAI_BASE_URL=f"http://127.0.0.1:{server.server_port}/v1",
                    MODEL_NAME="fake", OPENAI_API_KEY="x", MODEL_API_KEY="x")
  if MODE == "quiet":  # the submitted setting: nothing of the task may appear in the logs
    os.environ.pop("PLE_VERBOSE", None)
  else:
    os.environ["PLE_VERBOSE"] = "1"
  if MODE == "closing":
    os.environ.update(PLE_BLIND="0", PLE_CLOSING="1")
  if MODE == "tokens":  # one long phase must not run past the token limit of the evaluation
    os.environ.update(PLE_BLIND="0", PLE_TOKEN_CAP="6000", PLE_TOKEN_STOP="8000")
  sys.path.insert(0, str(ROOT / "harness" if (ROOT / "harness").is_dir() else ROOT.parent))  # in the entry the harness is two folders up
  import harness, contextlib, io
  err, t0 = io.StringIO(), time.time()
  session = LocalSession(str(proj), 60)
  with contextlib.redirect_stderr(err):
    final = asyncio.run(harness.solve(session))
  out, log = err.getvalue(), "\n".join(LOGS)
  print(out); print("FINAL MESSAGE:", final); print(f"{len(CALLS)} model calls, {time.time() - t0:.0f} s")
  print(f"thought signatures: {len(SIGNED)} given, {len(UNSIGNED)} calls came back without theirs")
  if UNSIGNED or not SIGNED:
    print("FAIL thought signatures"); sys.exit(1)
  if MODE == "quiet":
    words = ("posts", "tank", "superseded", "design.json", "memo", "plan.pdf", "spec.txt", "/tmp/ple_t", "8 kN")
    leaks = [(w, line[:200]) for w in words for line in (out + "\n" + log).splitlines() if w in line.lower()]
    print("LEAKS", leaks[:10]); print("FAIL quiet logs" if leaks else "ok   nothing of the task is in the logs")
    if leaks or not final.startswith("FINAL") or "Traceback" in out:
      sys.exit(1)
    print("ALL PASSED quiet"); return
  def made(name):
    p = Path("/tmp/ple_t/out") / name
    return p.read_text() if p.exists() else ""
  design, memo = json.loads(made("design.json") or "null"), made("memo.md")
  if MODE == "tokens":
    import agent_core
    used = agent_core.SPENT["input"] + agent_core.SPENT["output"]
    tests = {
        "the running phase was stopped": "token budget used up" in log,
        "no new phase was started": "tokens used" in out,
        "after the call that crosses the limit only the summary and the hand-over follow": 8000 < used <= 8000 + 3 * 1050,
        "there is a hand-over message": bool(final.strip()), "no error": "Traceback" not in out}
    for k, ok in tests.items():
      print("ok  " if ok else "FAIL", k)
    print("tokens", used)
    if not all(tests.values()):
      print("\n".join(l[:260] for l in LOGS)); sys.exit(1)
    print("ALL PASSED tokens"); return
  if MODE == "closing":
    tests = {
        "the closing review ran on the one changed file": "closing review: 1 deliverables changed" in out,
        "it saw the version before and after": CLOSING_SAW == [(True, True)],
        "its accidental edit was undone and the invented item is gone": memo.strip().endswith("Fastening: P5"),
        "the rest of the files is untouched": design == {"posts": 6} and "superseded" in memo,
        "the hand-over was written": final.startswith("FINAL"), "no error": "Traceback" not in out}
    for k, ok in tests.items():
      print("ok  " if ok else "FAIL", k)
    if not all(tests.values()):
      print("MEMO", repr(memo), "DESIGN", design, CLOSING_SAW); sys.exit(1)
    print("ALL PASSED closing"); return
  tests = {
      "final message is the designer's hand-over": final.startswith("FINAL"),
      "files were read from the task text": "['/tmp/ple_t/out/design.json', '/tmp/ple_t/out/memo.md']" in out,
      "giving up was refused": "stop refused" in log and "Giving up earns nothing" in log,
      "own checks were demanded": "checks.py reports nothing" in log and "own=(1, 0)" in out,
      "missing deliverable got made": "superseded" in memo.lower(),
      "reviewer's accidental edit was undone": "broken" not in memo,
      "designer was kept out of the checker's folder": "[designer] bash" in log and "ls /tmp/ple_check" in log,
      "the design was closed to the checker from the start": MODE == "dumbchecker" or any("designer's unfinished file" in t for t in CHECKER_SAW),
      "the checker could not write a design": MODE == "dumbchecker" or any("deliverables are the designer's work" in t for t in CHECKER_SAW),
      "the checker could still name the files in its own notes": MODE == "dumbchecker" or any("written" in t for t in CHECKER_SAW),
      "the last deliverable of a list without line end was missed and made": "work order" in out,
      "the checker was kept out of the designer's notes": MODE == "dumbchecker" or "cat /tmp/ple_work/ledger.md" in log,
      "nothing of the checker is left on disk": not Path("/tmp/ple_check").exists(),
  }
  if MODE == "falsealarm":
    tests["two repairs were tried"] = out.count("does not get through to the files") == 2
    tests["checks that never met the files went to the reviewer"] = "could not test, left to the reviewer: L01" in out
    tests["they are no findings"] = "blind_hard_fail=0" in out and "blind_hard_fail=1" not in out and "blind_hard_fail=2" not in out
  if MODE not in ("dumbchecker", "falsealarm"):
    tests.update({
        "blind check found the broken load case": "blind_hard_fail=2" in out or "blind_hard_fail=1" in out,
        "design ends with 6 posts (fixed, and the worse version undone)": design == {"posts": 6},
        "waiver with a real quote accepted": "waiver L03: accepted" in out,
        "waiver without a real quote rejected": "waiver L01: REJECTED" in out,
        "invented limit marked": "'notfound': 1" in out,
        "worse round was undone": "worse" in out and "restored" in out,
        "the checker had to write its findings": MODE == "wrongname" or "findings.md does not exist yet" in log,
        "a program that waits for an argument was refused": "it waits for an argument" in log,
        "a check that passes without files was refused": "vacuous=1" in out and "test nothing: L04" in log,
        "the corrected program was proven": "vacuous=0" in out,
    })
  if MODE in ("normal", "wrongname"):
    tests["the checker saw the drawing"] = "checker" in PICTURES
  if MODE == "wrongname":
    tests["limits without a source were refused"] = "5 of 5 quotes are in no document" in out and "1 of 5 quotes are in no document" in out
  if MODE in ("normal", "novision", "wrongname"):
    tests["the program was sent back only when it never met the files"] = (
        ("does not get through to the files" in out) == (MODE == "wrongname"))
  if MODE == "novision":
    import agent_core
    tests["pictures were switched off after the refusal"] = agent_core.VISION["on"] is False
  bad = [k for k, ok in tests.items() if not ok]
  for k, ok in tests.items():
    print("ok  " if ok else "FAIL", k)
  if bad or "Traceback" in out:
    print("--- agent log\n" + "\n".join(l[:260] for l in LOGS))
    sys.exit(1)
  print("ALL PASSED", MODE)


main()
