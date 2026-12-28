# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Inside a container: runs the harness on one made-up project with a real model and grades it twice, after the build and at the end.

stdin: {"key", "base_url", "model", "project", "minutes", "env"}. The key never enters the environment of the model's shell,
and the project definitions (with the answers) are deleted before the model starts. Prints one JSON line "RESULT {...}".
"""
import asyncio, base64, contextlib, io, json, os, re, shutil, sys, time
from pathlib import Path

job = json.loads(sys.stdin.read())
clean = {k: v for k, v in os.environ.items()}  # the environment of the model's shell: without the key
os.environ.update({"MODEL_BASE_URL": job["base_url"], "OPENAI_BASE_URL": job["base_url"], "MODEL_NAME": job["model"], "MODEL_API_KEY": job["key"],
                   "OPENAI_API_KEY": job["key"], "REASONING_EFFORT": "high", "PLE_VERBOSE": "1", **job.get("env", {})})
sys.path[:0] = ["/bench/harness", "/bench"]
import projects, harness, plant  # noqa: E402
shutil.rmtree("/bench")
P = projects.PROJECTS[job["project"]]
work = Path("/work/project"); work.mkdir(parents=True)
for name, text in P["files"].items():
  (work / name).write_text(text)
Path(projects.OUT).mkdir()
LOGS = []


class Session:
  """The evaluator's side of the bridge, on this machine."""
  workdir, instruction, mcp_servers, final_message, limits = str(work), P["task"], [], "", {}

  def __init__(self, minutes):
    self.deadline = time.monotonic() + minutes * 60

  def time_left(self):
    return self.deadline - time.monotonic()

  async def exec(self, command, timeout_sec=120):
    p = await asyncio.create_subprocess_exec("bash", "-c", command, cwd=self.workdir, env=clean, start_new_session=True,
                                             stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
      out, _ = await asyncio.wait_for(p.communicate(), timeout_sec)
    except asyncio.TimeoutError:
      with contextlib.suppress(ProcessLookupError):
        os.killpg(p.pid, 9)
      return {"exit_code": 124, "output": "timed out", "truncated": False, "timed_out": True}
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


def graded(root):
  return projects.grade(job["project"], lambda f: Path(root + projects.OUT, f).read_text())


if job["tag"].startswith("plant"):  # no designer: how many planted errors does the checker find?
  plant.main(job, Session(job["minutes"]), LOGS)
  sys.exit(0)

err, t0, crash = io.StringIO(), time.time(), ""
try:
  with contextlib.redirect_stderr(err):
    asyncio.run(harness.solve(Session(job["minutes"])))
except BaseException as e:  # pylint: disable=broad-except
  crash = f"{type(e).__name__} {e}"[:300].replace(job["key"], "***")
out = (err.getvalue() + "\n--- agent log\n" + "\n".join(l[:400] for l in LOGS)).replace(job["key"], "***")
measures = re.findall(r"MEASURE (.*?): missing=(\d+) gate=(\d+) blind_hard_fail=(\d+) blind_soft_fail=(\d+) blind=(\{.*?\})", out)
Path("/log.txt").write_text(out)
print("RESULT " + json.dumps({k: job[k] for k in ("model", "project", "tag")} | {
    "seconds": round(time.time() - t0), "tokens": harness.spent(), "crash": crash, "build": graded("/tmp/ple_work/snap_build"), "final": graded(""),
    "measures": [list(m) for m in measures]}))
