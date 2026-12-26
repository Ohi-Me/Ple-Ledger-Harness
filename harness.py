# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Two-key harness: a design is released only when a checker who never saw it agrees.

  prep (no tokens)  -> index of the project folder, all documents as searchable text
  designer          -> intake (ledger) -> build -> fix rounds, one conversation
  blind checker     -> in parallel, from the documents alone: limits with literal quotes, a test program, findings
  reviewer          -> fresh eyes: settles disagreements by the source text, attacks shared assumptions, finds omissions
  red team          -> once everything passes: looks for what nobody thought of

Why: a designer's own checks repeat the designer's misreading of the documents and report zero errors. The harness
runs the blind check itself, accepts a waiver only with a quote that a program finds in the documents, keeps the best
version of the files, and lets nobody stop while a deliverable is missing or broken. Nothing here knows any task.
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import sys
import time

import agent_core
import prompts
from prompts import CHECK, DOCS, WORK
import taskbridge
import viewer

shown = agent_core.shown  # what may be logged of text with task content

DEFAULT_BUDGET = 6 * 3600  # used when the task is untimed
# cumulative share of the task's time at which each phase must stop
SHARES = {
    "intake": float(os.environ.get("PLE_INTAKE_END", "0.14")),
    "checker": float(os.environ.get("PLE_CHECKER_END", "0.45")),
    "build": float(os.environ.get("PLE_BUILD_END", "0.58")),
    "review": float(os.environ.get("PLE_REVIEW_END", "0.70")),
    "fix": float(os.environ.get("PLE_FIX_END", "0.95")),
}
MIN_PHASE_SEC = 240  # skip a phase that would get less than this
ROUNDS = int(os.environ.get("PLE_ROUNDS", "5"))
TOKEN_CAP = float(os.environ.get("PLE_TOKEN_CAP", "85e6"))  # the evaluation stops a task at 100M tokens
# switches for ablation runs
OWN_MINUTES = float(os.environ.get("PLE_MINUTES", "0"))
BLIND = os.environ.get("PLE_BLIND", "1") == "1"
EARNED_STOP = os.environ.get("PLE_EARNED_STOP", "1") == "1"
MAX_REFUSALS = int(os.environ.get("PLE_MAX_REFUSALS", "5"))  # per phase
BUILD_CHECKPOINTS = tuple(float(x) for x in os.environ.get("PLE_BUILD_CHECKPOINTS", "0.25,0.5,0.75").split(","))
SAVE_LEDGER_SEC = 420
HERE = Path(__file__).parent
PREP_SRC = (HERE / "prep.py").read_text(encoding="utf-8")
GATE_SRC = (HERE / "gate.py").read_text(encoding="utf-8")
FILE_PATH = re.compile(r"(?<![\w/])(/(?:[\w.+-]+/)+[\w.+-]*\.[A-Za-z][A-Za-z0-9]{1,5})(?![\w/])")  # absolute path of a file in the task text
GIVES_UP = re.compile(r"\b(i'?m (sorry|afraid)|i can(no|['’])?t|cannot (be )?(complet|produc|deliver|finish)|unable to|infeasible|"
                      r"out of time|not enough time|not possible)", re.I)

PROBE = r"""python3 - <<'PY' 2>&1 | tail -c 3000
import importlib.util as u, shutil, sys
mods = "numpy scipy pandas sympy openpyxl xlsxwriter docx pptx reportlab fpdf fitz pypdf pdfplumber matplotlib ezdxf ifcopenshell cadquery trimesh shapely networkx pulp ortools pint CoolProp fluids ht".split()
print("python", sys.version.split()[0])
print("available:", " ".join(m for m in mods if u.find_spec(m)))
print("missing:", " ".join(m for m in mods if not u.find_spec(m)))
print("tools:", " ".join(t for t in "pdftotext libreoffice soffice gs convert java node".split() if shutil.which(t)))
PY
echo "cpus=$(nproc)" """

# Runs the designer's checks.py; prints "pass fail exit" on the last line.
RUN_CHECKS = WORK + r"""/checks.py >/tmp/ple_work/checks.out 2>&1; rc=$?
p=$(grep -c -E '^PASS:' /tmp/ple_work/checks.out); f=$(grep -c -E '^FAIL:' /tmp/ple_work/checks.out)
echo "$p $f $rc" """

SNAPSHOT = r"""set -e; d=/tmp/ple_work/snap_{tag}; rm -rf "$d"; mkdir -p "$d"
[ -f /tmp/ple_work/deliverables.txt ] || exit 0
while IFS= read -r f || [ -n "$f" ]; do [ -n "$f" ] && [ -e "$f" ] && cp -a --parents "$f" "$d" || true; done < /tmp/ple_work/deliverables.txt
echo snap_ok"""
RESTORE = r"""d=/tmp/ple_work/snap_{tag}; [ -d "$d" ] && cp -a "$d"/. / && echo restored"""

# Which listed deliverables exist (non-empty)? "NOLIST" when deliverables.txt is missing/empty.
DELIV_STATUS = r"""f=/tmp/ple_work/deliverables.txt; [ -s "$f" ] || { echo NOLIST; exit 0; }
while IFS= read -r p || [ -n "$p" ]; do [ -z "$p" ] && continue; if [ -d "$p" ] && [ -n "$(ls -A "$p")" ]; then echo "OK $p"
elif [ -f "$p" ] && [ -s "$p" ]; then echo "OK $p"; else echo "MISSING $p"; fi
done < "$f" """

# Looks up quotes in the project's text. Prints "<n> ok | elsewhere <file> | picture | notfound | none".
QUOTES = r'''
import json, os, re, sys
def norm(s):
  return re.sub(r"[^a-z0-9.%/<>=-]+", " ", s.lower()).strip()
docs, base = {}, "/tmp/ple_docs/text"
for top in (base, os.getcwd()):
  for d, sub, fs in os.walk(top):
    if d == "/":
      sub[:] = [s for s in sub if s not in ("proc", "sys", "dev", "usr", "lib", "lib64", "bin", "sbin", "etc", "var", "run", "boot", "root", "tmp", "opt")]
    for f in fs:
      p = os.path.join(d, f)
      if top != base and f.rsplit(".", 1)[-1].lower() not in ("txt", "md", "csv", "tsv", "json", "xml", "yaml", "yml", "py", "eml", "html"):
        continue
      try:
        if os.path.getsize(p) < 20_000_000:
          docs[p] = " " + norm(open(p, encoding="utf-8", errors="replace").read()) + " "
      except OSError:
        pass
def hit(q, t):
  if q in t:
    return True
  w = q.split()
  if len(w) < 6:
    return False
  g = [" ".join(w[k:k + 3]) for k in range(len(w) - 2)]  # extraction breaks lines and columns
  return sum(a in t for a in g) / len(g) >= 0.7
for i, x in enumerate(json.load(open(sys.argv[1]))):
  q, want = norm(str(x.get("quote") or "")), os.path.basename(str(x.get("file") or "").strip()).lower()
  if len(q) < 4:
    print(i, "none"); continue
  where = [p for p, t in docs.items() if hit(q, t)]
  if any(want and want in p.lower() for p in where):
    print(i, "ok")
  elif where:
    print(i, "elsewhere", os.path.basename(where[0]))
  elif want.rsplit(".", 1)[-1] in ("pdf", "png", "jpg", "jpeg", "tif", "tiff", "gif", "bmp", "webp", "dwg", "dxf") and not any(
      want in p.lower() and len(t) > 200 for p, t in docs.items()):
    print(i, "picture")  # the cited file is a drawing without usable text: a program cannot decide
  else:
    print(i, "notfound")
'''


# Runs a check program while every deliverable is hidden from it, and prints which deliverables it tried to open.
# A check that passes on nothing tests nothing.
HIDDEN = r'''
import builtins, json, os, runpy, sys
paths = [os.path.normpath(p) for p in json.load(open("/tmp/ple_docs/hidden.json"))]
tried = set()
def hook(event, args):
  if event != "open" or not isinstance(args[0], (str, bytes)):
    return
  p = os.path.normpath(os.path.join(os.getcwd(), os.fsdecode(args[0])))
  for d in paths:
    if p == d or p.startswith(d + "/"):
      tried.add(d)
      raise FileNotFoundError(2, "No such file or directory", p)
sys.addaudithook(hook)
real_stat, real_import = os.stat, builtins.__import__
def stat(path, *a, **k):  # os.path.exists, isfile, getsize and pathlib ask here
  if isinstance(path, (str, bytes, os.PathLike)):
    hook("open", (os.fspath(path),))
  return real_stat(path, *a, **k)
os.stat = stat
OPENERS = {"ifcopenshell": "open", "fitz": "open", "pymupdf": "open", "cv2": "imread"}  # these open files in C, past the audit hook
def guarded(name, *a, **k):
  m = real_import(name, *a, **k)
  top = name.split(".")[0]
  f = getattr(sys.modules.get(top), OPENERS.get(top, ""), None)
  if callable(f) and not getattr(f, "ple", False):
    def opener(*a, _f=f, **k):
      for v in [*a[:1], *k.values()]:
        if isinstance(v, (str, os.PathLike)):
          hook("open", (os.fspath(v),))
      return _f(*a, **k)
    opener.ple = True
    setattr(sys.modules[top], OPENERS[top], opener)
  return m
builtins.__import__ = guarded
sys.argv = [sys.argv[1]]
try:
  runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as e:
  if isinstance(e.code, str):
    print(e.code)
except BaseException as e:
  print("STOPPED", type(e).__name__, str(e)[:200])
finally:
  sys.stdout.flush()
  print("TRIED", len(tried))
'''
RESULT_LINE = re.compile(r"\s*(PASS|FAIL|SKIP)\s*:\s*\[?([A-Za-z]+[-_ ]?\d+\w*)\]?[:,]?\s*(.*)")


def log(msg: str) -> None:
  print(f"[harness {time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def cut(text: str, limit: int) -> str:
  return text if len(text) <= limit else text[: limit * 2 // 3] + "\n...[cut]...\n" + text[-limit // 3:]


def spent() -> int:
  return agent_core.SPENT["input"] + agent_core.SPENT["output"]


def section(title: str, text: str, limit: int = 40_000) -> str:
  return f"\n\n# {title}\n{cut(text.strip(), limit)}" if text and text.strip() else ""


class State:
  """What the harness itself measured on the current files."""

  def __init__(self, gate: list[str], blind: list[dict], own: tuple[int, int] | None, missing: list[str]):
    self.gate, self.blind, self.own, self.missing = gate, blind, own, missing
    self.hard = [r for r in blind if r["state"] == "FAIL" and r["hard"]]
    self.soft = [r for r in blind if r["state"] == "FAIL" and not r["hard"]]
    self.tight = [r for r in blind if r["state"] == "PASS" and r["hard"] and r["margin"] is not None and 0 <= r["margin"] < 0.5]

  @property
  def key(self) -> tuple:
    """Smaller is better. The designer's own checks decide only between otherwise equal versions."""
    return len(self.missing), len(self.gate), len(self.hard), len(self.soft), self.own[1] if self.own else 0

  @property
  def clean(self) -> bool:
    return not (self.missing or self.gate or self.hard or self.soft or (self.own and self.own[1]))

  def __str__(self) -> str:
    n = {s: sum(r["state"] == s for r in self.blind) for s in ("PASS", "FAIL", "SKIP")}
    return (f"missing={len(self.missing)} gate={len(self.gate)} blind_hard_fail={len(self.hard)} "
            f"blind_soft_fail={len(self.soft)} blind={n} own={self.own}")


class Job:
  """One task from start to hand-over."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.start = time.monotonic()
    left = session.time_left()
    if OWN_MINUTES and (left is None or left > OWN_MINUTES * 60):  # shorter own dev runs; the submitted entry leaves this unset
      session.deadline, left = self.start + OWN_MINUTES * 60, OWN_MINUTES * 60
    self.total = left if left and left > 0 else DEFAULT_BUDGET
    self.designer = agent_core.Agent(session)
    self.designer.forbid = (CHECK,)
    self.checker: agent_core.Agent | None = None
    self.task_text = session.instruction
    self.index = ""
    self.limits: list[dict] = []
    self.check_src = self.findings = self.asked = ""
    self.waived: dict[str, str] = {}
    self.settled = False  # repairs of the check program are over: a check that never met the files is no finding any more
    self.vacuous: set[str] = set()  # checks that pass even without any deliverable
    self.blank: set[tuple[str, str]] = set()  # (id, text) of every FAIL that the program prints without any deliverable
    self.summary = ""
    self.refusals = 0
    self.secret: tuple[str, ...] = ()  # where the design will appear: closed to the checker from the first minute
    self.asked_files: list[str] = []  # files named in the task text that did not exist at the start

  # -- time ------------------------------------------------------------------------------------------------------------

  def stop(self, phase: str) -> float:
    return self.start + self.total * SHARES[phase]

  def room(self, phase: str) -> float:
    return self.stop(phase) - time.monotonic()

  # -- container helpers ------------------------------------------------------------------------------------------------

  async def sh(self, command: str, timeout: int = 120) -> str:
    try:
      return (await self.session.exec(f"cd '{self.session.workdir}' && {command}", timeout_sec=timeout)).get("output", "") or ""
    except Exception as e:  # pylint: disable=broad-except
      return f"(failed: {e!r})"

  async def read(self, path: str, limit: int = 40_000) -> str:
    try:
      return cut((await self.session.read_file(path)).decode("utf-8", "replace"), limit)
    except Exception:  # pylint: disable=broad-except
      return ""

  async def write(self, path: str, text: str) -> bool:
    try:
      await self.session.write_file(path, text)
      return True
    except Exception as e:  # pylint: disable=broad-except
      log(f"file not written: {type(e).__name__} {shown(f'{path} {e}')}")
      return False

  # -- phases ----------------------------------------------------------------------------------------------------------

  async def run(self, agent: agent_core.Agent, name: str, until: float, **kw) -> str:
    """One agent phase; a failure is logged and never ends the task."""
    left = until - time.monotonic()
    if left < MIN_PHASE_SEC:
      log(f"skip {name} ({left:.0f}s)")
      return ""
    if spent() > TOKEN_CAP:
      log(f"skip {name}: {spent() / 1e6:.0f}M tokens used")
      return ""
    log(f"phase {name}: {left / 60:.1f} min")
    try:
      out = await agent.run(stop_at=until, **kw)
    except Exception as e:  # pylint: disable=broad-except
      log(f"phase {name} failed: {type(e).__name__} {shown(e, 400)}")
      out = ""
    log(f"phase {name} done ({spent() / 1e6:.2f}M tokens so far): {shown(out)!r}")
    return out

  async def look(self, agent: agent_core.Agent, name: str, until: float, **kw) -> str:
    """A reviewing phase: whatever the reviewer changed in the deliverables by accident is put back."""
    await self.sh(SNAPSHOT.format(tag="look"), 300)
    out = await self.run(agent, name, until, **kw)
    await self.sh(RESTORE.format(tag="look"), 300)
    return out

  async def prepare(self) -> None:
    await self.sh(f"mkdir -p {WORK} && touch {WORK}/.start", 30)
    probe = await self.sh(PROBE, 90)
    log(f"probe: {shown(probe.strip()[-500:], 500)}")
    self.task_text += "\n\n(Container environment, probed by the harness:\n" + probe.strip() + ")"
    named = list(dict.fromkeys(FILE_PATH.findall(self.session.instruction)))[:60]
    if named:
      out = await self.sh("for f in " + " ".join(f"'{p}'" for p in named) + '; do [ -e "$f" ] || echo "NEW $f"; done', 30)
      self.asked_files = [line[4:] for line in out.splitlines() if line.startswith("NEW ")]
      log(f"files the task text asks for: {len(self.asked_files)} {shown(self.asked_files, 600)}")
      folders = sorted({os.path.dirname(p) for p in self.asked_files} - {"/", "", "/tmp", "/app", self.session.workdir})
      out = await self.sh("for d in " + " ".join(f"'{p}'" for p in folders) + '; do [ -n "$(find "$d" -type f 2>/dev/null | head -1)" ] || echo "EMPTY $d"; done', 60) if folders else ""
      self.secret = tuple(self.asked_files) + tuple(w for line in out.splitlines() if line.startswith("EMPTY ") for w in (line[6:] + "/", "cd " + line[6:]))
    if not await self.write("/tmp/ple_prep.py", PREP_SRC):
      return
    out = await self.sh("timeout 240 python3 /tmp/ple_prep.py 180", 260)
    log("prep: " + shown(" ".join(out.split())[-200:]))
    pdfs = [line[9:] for line in out.splitlines() if line.startswith("NEED_PDF ")]
    if pdfs:  # this container has no PDF reader: extract on the harness side
      notes, t0 = [], time.monotonic()
      for path in pdfs:
        if time.monotonic() - t0 > min(300, 0.05 * self.total):
          notes.append(f"{path} | text not extracted (time limit): use view_image")
          continue
        try:
          text = await viewer.extract_pdf(self.session, path)
          await self.session.write_file(f"{DOCS}/text{path}.txt", text)
          body = re.sub(r"=== [^\n]* ===", " ", text)
          pages = text.count("=== page ")
          thin = ", scanned or drawn (almost no text): use view_image" if len(body.strip()) < 60 * pages + 40 else ""
          notes.append(f"{path} | {pages} pages{thin} | {' '.join(body.split())[:110]}")
        except Exception as e:  # pylint: disable=broad-except
          notes.append(f"{path} | no text extracted ({str(e)[:80]}): use view_image")
      await self.session.write_file(f"{DOCS}/index.md", "\n# PDF contents\n" + "\n".join(notes) + "\n", append=True)
      log(f"prep: {len(pdfs)} PDF(s) extracted by the harness")
    await self.write(f"{DOCS}/text/TASK.txt", self.session.instruction)  # quotes from the task itself are found here
    self.index = await self.read(f"{DOCS}/index.md", 14_000)

  async def missing(self) -> list[str]:
    """Deliverables that are not on disk; [""] when none is on record."""
    out = (await self.sh(DELIV_STATUS, 60)).strip()
    if out.startswith("NOLIST") and self.asked_files:
      # the designer did not write the list, but the task text names the files
      await self.write(f"{WORK}/deliverables.txt", "\n".join(self.asked_files) + "\n")
      out = (await self.sh(DELIV_STATUS, 60)).strip()
    if out.startswith("NOLIST") or not out:
      return [""]
    return [line[8:] for line in out.splitlines() if line.startswith("MISSING ")]

  async def deliverable_gap(self) -> str | None:
    await self.hide_drafts()
    gone = await self.missing()
    if not gone:
      return None
    if gone == [""]:
      return (f"Harness check: {WORK}/deliverables.txt is missing or empty, so no deliverable is on record. Stop "
              "analysing now. In your next turns write deliverables.txt and a complete, correctly formatted first "
              "draft of EVERY deliverable at its exact path, then refine. A gradable file always beats a perfect "
              "analysis with no file.")
    return ("Harness check: these deliverables do not exist yet:\n" + "\n".join(gone[:20]) + "\nStop analysing and "
            "write a complete first draft of each one now, then refine. Do it one file at a time: a short script for "
            "the first missing file, run it in this turn, check that the file exists, then the next.")

  async def may_stop(self, answer: str) -> str | None:
    """An answer ends a design phase only when the files exist, hold finished content and pass the designer's own checks."""
    if not EARNED_STOP or self.refusals >= MAX_REFUSALS or (self.designer.time_left() or 0) < 150:
      return None
    gone = await self.missing()
    broken = [] if gone else await self.gate()
    own = None if gone or broken else await self.own_checks()
    if not gone and not broken and own and not own[1]:
      return None
    self.refusals += 1
    minutes = int((self.designer.time_left() or 0) // 60)
    if gone == [""]:
      return (await self.deliverable_gap() or "") + f"\nYou have {minutes} minutes left."
    text = f"The job is not finished and you have {minutes} minutes left. "
    if GIVES_UP.search(answer):
      text += ("Giving up earns nothing; every requirement that a file meets earns credit, so an incomplete but honest "
               "attempt always counts. Work step by step and use the tools. ")
      if agent_core.VISION["on"]:
        text += "Whatever is only in a drawing can be read with view_image (zoom in with region). "
    if gone:
      return (text + f"{len(gone)} deliverable(s) are missing. Do only this one now: {gone[0]}\nWrite a short script "
              "that makes it from the project's real values, run it, and open the result. Then continue with the rest: "
              + ", ".join(gone[1:8]))
    if broken:
      return (text + "The harness opened your files and found content that is unusable or unfinished:\n- " + "\n- ".join(broken[:12])
              + "\nReplace every placeholder and every invented value by the real one now: look it up in the documents or "
              "compute it, one file at a time.")
    if own is None:
      return (text + f"The files exist, but {WORK}/checks.py reports nothing, so nobody knows whether they are right. Write it now: "
              "it opens the deliverable files and prints one PASS: or FAIL: line for every requirement of the ledger, in every "
              "load or operating case. Run it and correct whatever fails.")
    failed = await self.sh(f"grep -E '^FAIL:' {WORK}/checks.out | head -15", 30)
    return text + f"Your own checks still report {own[1]} failure(s):\n{cut(failed.strip(), 2500)}\nCorrect the design, not the checks."

  async def intake(self) -> str:
    async def ledger_gap() -> str | None:
      if (await self.read(f"{WORK}/ledger.md", 200)).strip():
        return None
      return (f"Harness check: {WORK}/ledger.md does not exist yet. Write it now with what you already know (and "
              f"{WORK}/deliverables.txt), then continue reading and update it.")
    d, now = self.designer, time.monotonic()
    d.checkpoints = [(now + 0.6 * self.room("intake"), ledger_gap)]
    said = await self.run(d, "intake", self.stop("intake"), system=prompts.INTAKE,
                          user=f"# TASK\n{self.task_text}" + section("FILE INDEX", self.index),
                          wrap_note=f"{WORK}/ledger.md")
    ledger = await self.read(f"{WORK}/ledger.md")
    await self.hide_drafts()
    if not ledger.strip() and d.messages and self.room("build") > 2 * SAVE_LEDGER_SEC:
      log("ledger.md missing after intake: dedicated save turn")
      await self.run(d, "save ledger", time.monotonic() + SAVE_LEDGER_SEC, user=prompts.SAVE_LEDGER, keep=True)
      ledger = await self.read(f"{WORK}/ledger.md")
    if not ledger.strip() and said.strip():
      ledger = "(saved by the harness from the intake summary)\n\n" + said
      await self.write(f"{WORK}/ledger.md", ledger)
    return ledger

  async def hide_drafts(self) -> None:
    """The blind checker may name the deliverables in its program but not open the designer's drafts."""
    if self.checker:
      out = await self.sh(f"cat {WORK}/deliverables.txt 2>/dev/null", 30)
      self.checker.hidden = self.checker.sealed = self.secret + tuple(p.strip() for p in out.splitlines() if len(p.strip()) > 8 and p.strip().startswith("/"))

  async def build(self, ledger: str) -> None:
    d, now, span = self.designer, time.monotonic(), self.room("build")
    self.refusals = 0
    d.checkpoints = [(now + s * span, self.deliverable_gap) for s in BUILD_CHECKPOINTS]
    if d.messages:
      # what intake read stays in context
      said = await self.run(d, "build", self.stop("build"), keep=True, may_stop=self.may_stop, user=(
          f"Intake is over. You have about {span / 60:.0f} minutes for this phase."
          + section("REQUIREMENTS LEDGER (as saved)", ledger or "(none saved)") + "\n\n" + prompts.BUILD_STEP))
    else:
      said = await self.run(d, "build", self.stop("build"), system=prompts.BUILD, may_stop=self.may_stop,
                            user=f"# TASK\n{self.task_text}" + section("FILE INDEX", self.index)
                            + section("REQUIREMENTS LEDGER", ledger))
    d.checkpoints = []
    self.summary = said or self.summary
    # a deliverable the main conversation did not make gets its own short job with an uncluttered context
    gone = [p for p in await self.missing() if p]
    for n, path in enumerate(gone[:6]):
      until = min(time.monotonic() + 900, time.monotonic() + (self.room("review") - 60) / (min(len(gone), 6) - n))
      worker = d.clone("designer 2", forbid=(CHECK,), read_only=False)
      await self.run(worker, "work order" + (f" {path}" if agent_core.VERBOSE else ""), until, system=prompts.COMMON + prompts.NOTES, user=(
          prompts.WORK_ORDER.format(path=path) + f"\n\n# TASK\n{self.task_text}" + section("FILE INDEX", self.index, 8000)
          + section("REQUIREMENTS LEDGER", ledger, 16_000)))

  # -- the independent checker -----------------------------------------------------------------------------------------

  async def blind(self) -> None:
    """Derives limits, a test program and expected findings from the documents, without any view of the design."""
    c = self.checker = self.designer.clone("checker", forbid=(WORK,))
    c.own_folders, c.hidden = (CHECK,), self.secret
    c.sealed = self.secret  # it once wrote a design of its own into the delivery folder
    # its program runs as in the harness's own proof: the design does not exist for it yet
    await self.write(f"{DOCS}/hidden.json", json.dumps(sorted({p.rstrip("/") for p in self.secret if p.startswith("/")})))
    await self.write(f"{DOCS}/hidden.py", HIDDEN)
    c.rewrite = (re.compile(r"python3?\s+(?:-\w+\s+)*(?:%s/|\./)?check\.py" % re.escape(CHECK)), f"python3 {DOCS}/hidden.py {CHECK}/check.py")
    tries = unsourced = 0

    async def complete(_: str) -> str | None:
      nonlocal tries, unsourced
      tries += 1
      if tries > 8 or (c.time_left() or 0) < 120:
        return None
      raw, src = await self.read(f"{CHECK}/limits.json", 400_000), await self.read(f"{CHECK}/check.py", 400_000)
      if not raw.strip():
        return f"{CHECK}/limits.json does not exist yet. Write it now with every requirement you have found."
      try:
        items = json.loads(raw)
        assert isinstance(items, list) and all(isinstance(x, dict) and x.get("id") for x in items)
      except (ValueError, AssertionError) as e:
        return f"{CHECK}/limits.json is not a valid JSON list of objects with an id each: {e}. Correct it."
      if len(items) < 5:
        return f"limits.json has only {len(items)} requirement(s). Go through the task and every governing document again."
      lost = [str(x["id"]) for x, s in zip(items, await self.quotes(items)) if s in ("none", "notfound")]
      log(f"checker proof of sources: {len(lost)} of {len(items)} quotes are in no document")
      if len(lost) * 3 > len(items) and unsourced < 2:
        unsourced += 1
        return (f"Harness proof: a program looked up the quote of every limit in the task and the documents. It found no such words for "
                f"{len(lost)} of {len(items)}: {', '.join(lost[:30])}. A limit without its source is an assumption. For each one copy 5 to "
                f"25 words or the table row literally from its source (extracted text: {DOCS}/text) and name the file, or delete the limit.")
      if not src.strip():
        return f"{CHECK}/check.py does not exist yet. Write it now, one line of output per limit."
      try:
        compile(src, "check.py", "exec")
      except SyntaxError as e:
        return f"check.py does not compile: {e}. Correct it."
      if not (await self.read(f"{CHECK}/findings.md", 400)).strip():
        return f"{CHECK}/findings.md does not exist yet. Write it now."
      return await self.hollow(items)

    await self.run(c, "blind check", self.stop("checker"), system=prompts.CHECKER, may_stop=complete,
                   user=f"# TASK\n{self.task_text}" + section("FILE INDEX", self.index),
                   wrap_note=f"{CHECK}/limits.json and {CHECK}/check.py")
    raw = await self.read(f"{CHECK}/limits.json", 400_000)
    try:
      self.limits = [x for x in json.loads(raw) if isinstance(x, dict) and x.get("id")][:200]
    except (ValueError, TypeError):
      log("blind check: limits.json is not usable")
    self.check_src = await self.read(f"{CHECK}/check.py", 400_000)
    self.findings = await self.read(f"{CHECK}/findings.md", 16_000)
    self.asked = await self.read(f"{CHECK}/deliverables.txt", 6000)
    states = await self.quotes(self.limits)
    for x, s in zip(self.limits, states):
      x["quote_check"] = s
    log(f"blind check frozen: {len(self.limits)} limits, quotes "
        f"{ {k: sum(s.split()[0] == k for s in states) for k in ('ok', 'elsewhere', 'picture', 'notfound', 'none')} }, "
        f"check.py {len(self.check_src)} chars, findings {len(self.findings)} chars")
    await self.sh(f"rm -rf {CHECK}", 30)  # from here on it lives in the harness, out of the designer's sight

  async def hollow(self, items: list[dict]) -> str | None:
    """Proves that the check program tests the deliverables: run without them, it must not pass anything."""
    files = await self.sh(f"cat {CHECK}/deliverables.txt {WORK}/deliverables.txt 2>/dev/null", 30)
    hidden = {p.strip() for p in files.splitlines() if p.strip().startswith("/") and len(p.strip()) > 8} | set(self.asked_files)
    if not hidden:
      return f"{CHECK}/deliverables.txt is missing or empty. Write the absolute path of every file the task asks for, one per line."
    await self.write(f"{DOCS}/hidden.json", json.dumps(sorted(hidden)))
    await self.write(f"{CHECK}/files.txt", "\n".join(sorted(hidden)) + "\n")
    await self.write(f"{DOCS}/hidden.py", HIDDEN)
    out = await self.sh(f"timeout 120 python3 {DOCS}/hidden.py {CHECK}/check.py 2>&1 | tail -c 30000", 140)
    rows = [m.groups() for m in map(RESULT_LINE.match, out.splitlines()) if m]
    state = {i: s for s, i, _ in rows if s != "SKIP"} | {i: s for s, i, _ in rows if s == "FAIL"}
    self.blank = {(i, text[:300]) for s, i, text in rows if s == "FAIL"}
    self.vacuous = {i for i, s in state.items() if s == "PASS"}
    tested = {i for i, s in state.items() if s == "FAIL"}
    hard = [str(x["id"]) for x in items if x.get("hard", True)]
    log(f"checker proof without deliverables: tested={len(tested)} vacuous={len(self.vacuous)} of {len(items)} limits, {shown(out.strip()[-40:])!r}")
    advice = (" Each check must read its value from the deliverable (open the file, take the entry, recompute, compare with the "
              "limit) and say FAIL when the file or entry is missing.")
    if not rows and (re.search(r"usage|argv|argument", out, re.I)
                     or ("IndexError" in out and "argv" in await self.read(f"{CHECK}/check.py", 400_000))):
      return (f"Harness proof: your check.py printed no result line, because it waits for an argument. The harness runs exactly "
              f"`python3 {CHECK}/check.py`. Write the absolute paths into the program: {', '.join(sorted(hidden)[:6])}. "
              f"Its output was:\n{cut(out.strip(), 600)}")
    if not rows:
      return ("Harness proof: your check.py printed no line of the form `PASS: L01 value=... limit<=...`, `FAIL: L02 ...` or "
              f"`SKIP: L03 reason`. Print exactly one such line per limit.{advice} Its output was:\n{cut(out.strip(), 1200)}")
    if self.vacuous:
      return ("Harness proof: I ran your check.py while every deliverable was hidden from it. These checks still said PASS, so they "
              f"test nothing: {', '.join(sorted(self.vacuous)[:30])}." + advice)
    if len(tested) < min(len(hard), max(3, len(hard) // 2)):
      skipped = [i for i in hard if i not in tested][:30]
      return (f"Harness proof: your check.py really tests only {len(tested)} of {len(hard)} mandatory limits. Program tests for these "
              f"too, wherever a number, name or entry in the files can show it: {', '.join(skipped)}." + advice
              + f" Last output of your program:\n{cut(out.strip(), 1200)}")
    return None

  async def quotes(self, items: list[dict]) -> list[str]:
    if not items or not await self.write("/tmp/ple_docs/q.json", json.dumps(items)):
      return ["none"] * len(items)
    await self.write("/tmp/ple_docs/quotes.py", QUOTES)
    out, found = await self.sh("timeout 100 python3 /tmp/ple_docs/quotes.py /tmp/ple_docs/q.json", 110), {}
    for line in out.splitlines():
      n, _, state = line.partition(" ")
      if n.isdigit() and state:
        found[int(n)] = state
    return [found.get(i, "none") for i in range(len(items))]

  async def run_blind(self) -> tuple[list[dict], str]:
    """Runs the frozen check program on the current files. (results, raw output)"""
    if not self.check_src.strip():
      return [], ""
    await self.write(f"{CHECK}/check.py", self.check_src)
    await self.write(f"{CHECK}/limits.json", json.dumps(self.limits, indent=1))
    out = await self.sh(f"cat {WORK}/deliverables.txt > {CHECK}/files.txt 2>/dev/null; "
                        f"timeout 300 python3 {CHECK}/check.py 2>&1 | tail -c 60000; rm -rf {CHECK}", 320)
    known, results = {str(x["id"]): x for x in self.limits}, {}
    for line in out.splitlines():
      m = RESULT_LINE.match(line)
      if not m or m.group(2) in self.waived or (m.group(1) == "PASS" and m.group(2) in self.vacuous):
        continue
      x, margin = known.get(m.group(2), {}), re.search(r"margin\s*=?\s*(-?\d+(?:\.\d+)?)\s*%", m.group(3))
      r = {"id": m.group(2), "state": m.group(1), "text": m.group(3)[:300], "hard": bool(x.get("hard", True)),
           "margin": float(margin.group(1)) if margin else None, "limit": x}
      old = results.get(r["id"])
      if old is None or (old["state"] != "FAIL" and r["state"] == "FAIL"):  # one failing item fails the limit
        results[r["id"]] = r
    if self.settled:
      for i in self.unread(list(results.values())):
        results[i] |= {"state": "SKIP", "text": "this check says the same with and without the files: " + results[i]["text"]}
    return list(results.values()), out

  def unread(self, results: list[dict]) -> list[str]:
    """Checks that say the same with the finished files as without any file: they never met the files."""
    return [r["id"] for r in results if r["state"] == "FAIL" and (r["id"], r["text"]) in self.blank]

  async def repair_checker(self, results: list[dict], out: str) -> None:
    """The check program met the real files for the first time: let its author correct how it reads them."""
    if not (self.checker and self.checker.messages) or self.room("review") < MIN_PHASE_SEC + 60:
      return
    trace, same = "", self.unread(results)
    if same:
      trace = (f"These checks print the same FAIL as when no file existed, so they look in the wrong place: {', '.join(same[:40])}. "
               f"The harness writes {CHECK}/files.txt anew before every run, with the finished files only. A value of a source document must "
               f"be read from that document's own absolute path, and the value under test from the finished file.\n")
    listing = await self.sh(f"cat {WORK}/deliverables.txt 2>/dev/null | head -60 | while IFS= read -r f || [ -n \"$f\" ]; do ls -ld \"$f\"; done 2>&1", 30)
    trace += f"The finished files (also in files.txt):\n{cut(listing.strip(), 3000)}\nOutput of your program:\n{cut(out.strip()[-3000:], 3000)}"
    log(f"check program does not get through to the files: {len(results)} results, {len(same)} the same as without files")
    await self.write(f"{CHECK}/check.py", self.check_src)
    await self.write(f"{CHECK}/limits.json", json.dumps(self.limits, indent=1))
    await self.write(f"{CHECK}/deliverables.txt", self.asked)
    await self.sh(f"cat {WORK}/deliverables.txt > {CHECK}/files.txt", 30)
    self.checker.hidden, self.checker.rewrite = (), None  # the limits are frozen: now it may see how the files are laid out
    await self.look(self.checker, "repair check.py", time.monotonic() + min(600, self.room("review") * 0.4), keep=True,
                   user=prompts.CHECKER_REPAIR.format(trace=trace))
    src = await self.read(f"{CHECK}/check.py", 400_000)
    try:
      compile(src, "check.py", "exec")
      self.check_src = src or self.check_src
      await self.hollow(self.limits)  # the corrected program must still not pass anything without the files
    except SyntaxError as e:
      log(f"repaired check.py does not compile, keeping the first one: {type(e).__name__}")
    await self.sh(f"rm -rf {CHECK}", 30)

  # -- measuring and keeping the best version --------------------------------------------------------------------------

  async def gate(self) -> list[str]:
    """Problems found by the harness's own integrity gate; [] when clean or when it could not run."""
    if not await self.write(f"{WORK}/gate.py", GATE_SRC):  # rewritten each time: the model cannot soften it
      return []
    out = await self.sh(f"timeout 400 python3 {WORK}/gate.py 2>&1", 420)
    if "GATE_DONE" not in out:
      log(f"gate did not finish: {shown(out[-300:], 300)!r}")
    return [line[6:] for line in out.splitlines() if line.startswith("GATE: ")]

  async def own_checks(self) -> tuple[int, int] | None:
    out = await self.sh(f"[ -f {WORK}/checks.py ] && timeout 300 python3 {RUN_CHECKS}", 320)
    try:
      p, f, _ = out.strip().splitlines()[-1].split()
      return (int(p), int(f)) if int(p) + int(f) > 0 else None
    except (ValueError, IndexError):
      return None

  async def measure(self, when: str) -> State:
    blind, _ = await self.run_blind()
    state = State(await self.gate(), blind, await self.own_checks(), await self.missing())
    log(f"MEASURE {when}: {state}")
    return state

  def problems(self, state: State) -> str:
    """The measured problems, as the designer gets them: value, limit and the source text, never the check program."""
    text = ""
    if state.missing:
      text += section("MISSING DELIVERABLES", "\n".join(p or "no deliverable is on record in deliverables.txt" for p in state.missing))
    if state.gate:
      text += section("FILES THE HARNESS COULD NOT USE OR FOUND UNFINISHED", "- " + "\n- ".join(state.gate[:40]))
    rows = []
    for r in (state.hard + state.soft)[:40]:
      x = r["limit"]
      rows.append(f"- {r['id']} ({'mandatory' if r['hard'] else 'preferred'}): {x.get('what', '')} | measured: {r['text']} | source: "
                  f"{x.get('file', '?')}, {x.get('where', '?')}: \"{str(x.get('quote', ''))[:240]}\" | cases: {str(x.get('cases', ''))[:160]}")
    if rows:
      text += section("LIMITS THAT AN INDEPENDENT CHECK OF YOUR FILES FOUND BROKEN", "\n".join(rows))
    if state.tight:
      text += section("LIMITS MET BY LESS THAN 0.5 % (make sure that rounding cannot break them; do not enlarge anything that the documents want smallest, lightest or cheapest)",
                      "\n".join(f"- {r['id']}: {r['limit'].get('what', '')} | {r['text']}" for r in state.tight[:15]))
    return text

  async def take_waivers(self) -> None:
    """Accepts 'the check is wrong' only with words that a program finds in the documents."""
    raw = await self.read(f"{WORK}/waive.json", 60_000)
    if not raw.strip():
      return
    try:
      asked = [w for w in json.loads(raw) if isinstance(w, dict) and str(w.get("id")) not in self.waived]
    except (ValueError, TypeError):
      log("waive.json is not valid JSON")
      return
    for w, state in zip(asked, await self.quotes(asked)):
      ok = state.split()[0] in ("ok", "elsewhere", "picture")
      if ok:
        self.waived[str(w["id"])] = str(w.get("why", ""))[:200]
      log(f"waiver {w.get('id')}: {'accepted' if ok else 'REJECTED'} ({state}) {shown(w.get('why', ''), 120)}")
    await self.sh(f"rm -f {WORK}/waive.json", 20)

  async def improve(self, name: str, user: str, before: State, may_stop=None) -> State:
    """One designer round; the files go back to the earlier version when the harness measures them as worse."""
    self.refusals = 0
    await self.sh(SNAPSHOT.format(tag="round"), 300)
    said = await self.run(self.designer, name, self.stop("fix"), user=user, keep=True, may_stop=may_stop)
    after = await self.measure(f"after {name}")
    if after.key > before.key:
      await self.sh(RESTORE.format(tag="round"), 300)
      log(f"{name}: worse ({before.key} -> {after.key}), restored")
      self.designer.messages.append({"role": "user", "content": (
          "Note from the harness: that round made the files worse, so every deliverable was restored to its state "
          "before the round. Describe those files, not the edits of the round.")})
      return before
    self.summary = said or self.summary
    return after

  # -- the job ---------------------------------------------------------------------------------------------------------

  async def work(self) -> str:
    d = self.designer
    log(f"task start: {self.total / 60:.0f} min, blind={BLIND} earned_stop={EARNED_STOP} vision={agent_core.VISION['on']}")
    await self.prepare()
    d.mcp_text = await d.connect_mcp()
    blind = asyncio.create_task(self.blind()) if BLIND and self.room("checker") > 2 * MIN_PHASE_SEC else None
    try:
      ledger = await self.intake()
      await self.build(ledger)
      if blind:
        try:
          await asyncio.wait_for(asyncio.shield(blind), max(30, self.room("checker") + 240))
        except asyncio.TimeoutError:
          log("the blind checker did not finish in time")
        except Exception as e:  # pylint: disable=broad-except
          log(f"blind checker failed: {type(e).__name__} {shown(e, 400)}")
    finally:
      if blind and not blind.done():
        blind.cancel()
    ledger = await self.read(f"{WORK}/ledger.md") or ledger
    for _ in range(2):
      results, out = await self.run_blind()
      lost = len(self.unread(results))
      if not self.check_src or (results and "Traceback" not in out and lost < 2 and 4 * lost < len(results)):
        break
      await self.repair_checker(results, out)
    self.settled = True
    state = await self.measure("after build")
    await self.sh(SNAPSHOT.format(tag="build"), 300)

    reviewer = d.clone("reviewer")
    list_ = "\n".join(json.dumps({k: x.get(k) for k in ("id", "what", "op", "limit", "unit", "hard", "file", "where", "quote", "cases", "readings", "quote_check")},
                                 ensure_ascii=False) for x in self.limits)
    untested = [r for r in state.blind if r["state"] == "SKIP" and r["hard"]]
    if untested:
      log(f"limits the check program could not test, left to the reviewer: {', '.join(r['id'] for r in untested)}")
    review = await self.look(reviewer, "review", self.stop("review"), system=prompts.REVIEW if self.limits else prompts.REVIEW_OPEN, wrap_note=f"{WORK}/review.md", user=(
        f"# TASK\n{self.task_text}" + section("FILE INDEX", self.index, 6000) + section("DESIGNER'S LEDGER", ledger, 20_000)
        + section("DESIGNER'S SUMMARY", self.summary, 6000)
        + (section("CHECKER'S LIMITS (quote_check: did a program find the quote in the cited file?)", list_, 26_000) if self.limits else "")
        + section("CHECKER'S LIST OF FILES THE TASK ASKS FOR", self.asked, 3000)
        + section("CHECKER'S EXPECTED FINDINGS", self.findings, 9000)
        + (section("LIMITS NO PROGRAM COULD TEST: open the files and verify each one by hand",
                   "\n".join(f"- {r['id']}: {r['limit'].get('what', '')} | {r['text']}" for r in untested[:40])) if untested else "")
        + (self.problems(state) or "\n\n# MEASURED BY THE HARNESS\nno broken file and no failed check")))
    await self.take_waivers()
    if review.strip() and review.strip().upper() != "PASS":
      review = await self.read(f"{WORK}/review.md", 24_000) or review
    if self.waived:
      state = await self.measure("after waivers")

    attacked = optimised = False
    for n in range(1, ROUNDS + 1):
      left = self.room("fix")
      if left < MIN_PHASE_SEC or not d.messages or spent() > TOKEN_CAP:
        break
      lead = f"You have about {left / 60:.0f} minutes. "
      if n == 1 and (not state.clean or (review.strip() and review.strip().upper() != "PASS")):
        state = await self.improve("fix 1", lead + "The files were reviewed by an engineer who did not design them."
                                   + section("REVIEW", review, 24_000) + self.problems(state)
                                   + section("FACTS THE REVIEWER EXPECTS TO SEE STATED (verify each one in its source; state "
                                             "those that are true where they belong)", self.findings, 9000)
                                   + "\n\n# WHAT TO DO\n" + prompts.FIX_STEP, state, self.may_stop)
      elif not state.clean:
        before = state.key
        state = await self.improve(f"fix {n}", lead + "The harness measured the current files again."
                                   + self.problems(state) + "\n\n# WHAT TO DO\n" + prompts.FIX_STEP, state, self.may_stop)
        if state.key == before:
          # the same points twice without progress: the check may be wrong or the point out of reach
          for r in state.hard + state.soft:
            r["limit"]["stuck"] = r["limit"].get("stuck", 0) + 1
            if r["limit"]["stuck"] >= 2:
              self.waived[r["id"]] = "no progress in two rounds"
              log(f"{r['id']}: set aside after two rounds without progress")
          state = await self.measure("set aside")
      elif not attacked:
        attacked = True
        found = await self.look(d.clone("red team"), "red team", time.monotonic() + left * 0.45, system=prompts.RED_TEAM,
                               wrap_note=f"{WORK}/redteam.md", user=(
            f"# TASK\n{self.task_text}" + section("FILE INDEX", self.index, 6000) + section("DESIGNER'S SUMMARY", self.summary, 8000)
            + section("LEDGER", ledger, 14_000)))
        if found.strip() and found.strip().upper() != "PASS" and self.room("fix") > MIN_PHASE_SEC:
          found = await self.read(f"{WORK}/redteam.md", 20_000) or found
          state = await self.improve(f"fix {n} (red team)", lead + "A second reviewer attacked the finished files."
                                     + section("POINTS", found, 20_000) + "\n\n# WHAT TO DO\n" + prompts.FIX_STEP, state, self.may_stop)
      elif not optimised:
        optimised = True
        state = await self.improve(f"optimise {n}", prompts.OPTIMISE.format(minutes=int(left // 60)) + (section(
            "NO PROGRAM COULD TEST THESE LIMITS: after any change verify each one by hand", "\n".join(f"- {r['limit'].get('what', '')}" for r in untested[:30])) if untested else ""),
                                   state, self.may_stop)
      else:
        break  # clean, attacked and optimised: stop paying for more
    log(f"FINAL {state} waived={len(self.waived)} refusals={self.refusals} tokens={agent_core.SPENT}")

    # the hand-over is graded together with the files: a tool-free call in the designer's conversation
    try:
      d.stop_at = None
      d.messages.append({"role": "user", "content": prompts.FINAL + section(
          "FACTS A REVIEWER EXPECTS (use only those that hold for your files)", self.findings, 9000)})
      self.summary = agent_core.visible((await d.complete(tool_choice="none", head="")).text) or self.summary
    except Exception as e:  # pylint: disable=broad-except
      log(f"final summary failed: {type(e).__name__} {shown(e, 400)}")
    return self.summary or self.session.final_message


async def solve(session: taskbridge.Session) -> str:
  return await Job(session).work()
