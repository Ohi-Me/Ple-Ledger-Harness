# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Harness-owned integrity gate, run INSIDE the task container (python source is sent through exec).

The model's own checks.py tends to pass everything (dev run of 2026-12-21: "ALL CHECKS PASSED" on a dummy drawing), so
this script opens every listed deliverable, including archive members, and reports what is objectively broken or
unfinished. It knows nothing about any particular task. Output: one "GATE: ..." line per problem, then "GATE_DONE n".
"""
import csv, io, json, os, re, subprocess, sys, tempfile, zipfile

WORK = "/tmp/ple_work"
MARK = re.compile(r"\b(placeholder|dummy|lorem ipsum|to be determined|TBD|TODO|FIXME|simplified for (?:the )?(?:draft|now|testing)|"
                  r"for now|fake (?:data|value)|assumed for (?:the )?draft)\b", re.I)
problems = []


def say(name, text):
  line = f"GATE: {name}: {' '.join(str(text).split())[:260]}"
  if line not in problems:
    problems.append(line)


def marks(name, text):
  seen = 0
  for m in MARK.finditer(text):
    say(name, "unfinished content: ..." + text[max(0, m.start() - 50):m.end() + 50] + "...")
    seen += 1
    if seen == 3:
      break


# opened in a child process: some parsers crash the interpreter on bad files
CHILD = r"""
import sys
p = sys.argv[1]; k = sys.argv[2]
if k == "ifc":
  import ifcopenshell
  m = ifcopenshell.open(p)
  assert m.by_type("IfcProject"), "no IfcProject"
  assert m.by_type("IfcProduct"), "no products in the model"
  for e in m: e.get_info()  # a broken reference only shows (or crashes) when it is followed
  import re
  try:
    import ifcopenshell.validate as V
    log = V.json_logger(); V.validate(m, log)
    bad = [str(x.get("message", x)) for x in log.statements]
  except Exception:  # no validator here: say nothing rather than raise a false alarm
    bad = []
  kinds = {}  # thousands of violations usually have a handful of causes: name each cause once
  for b in bad:
    b = " ".join(b.split()); k = re.sub(r"#?\d+|'[^']*'", "*", b)[:120]
    kinds.setdefault(k, [0, b])[0] += 1
  for n, b in sorted(kinds.values(), reverse=True)[:6]:
    print("@@IFC schema violation, %d time(s) (%d in all), e.g.: %s" % (n, len(bad), b[:200]))
  parts = [e for e in m.by_type("IfcElement") if not e.is_a("IfcFeatureElement")]
  flat = [e for e in parts if not getattr(e, "Representation", None)]
  if flat:
    print("@@%d of %d building elements have no 3D shape (Representation is empty), e.g. %s '%s'" % (len(flat), len(parts), flat[0].is_a(), flat[0].Name))
  try:
    import ifcopenshell.geom as G, time
    cfg, t0, tried, lost = G.settings(), time.time(), 0, []
    for e in [e for e in parts if getattr(e, "Representation", None)][:60]:
      if time.time() - t0 > 20: break
      tried += 1
      try: G.create_shape(cfg, e)
      except Exception: lost.append(e)
    if lost: print("@@the 3D shape of %d of %d tested elements cannot be built, e.g. %s '%s'" % (len(lost), tried, lost[0].is_a(), lost[0].Name))
  except ImportError: pass
elif k == "dxf":
  import ezdxf
  d = ezdxf.readfile(p); ms = d.modelspace()
  assert len(ms) > 0, "modelspace is empty"
  for e in ms:
    if e.dxftype() == "TEXT": print(e.dxf.text)
    elif e.dxftype() == "MTEXT": print(e.plain_text())
  a = d.audit()
  assert not a.errors, "audit errors: " + str([x.message for x in a.errors[:3]])
elif k == "pdf":
  import fitz
  d = fitz.open(p)
  assert len(d) > 0, "no pages"
  for q in d: print(q.get_text())
elif k == "docx":
  import docx
  d = docx.Document(p)
  for q in d.paragraphs: print(q.text)
  for t in d.tables:
    for r in t.rows: print(" | ".join(c.text for c in r.cells))
elif k == "xlsx":
  import openpyxl
  d = openpyxl.load_workbook(p)
  for s in d:
    n = 0
    for r in s.iter_rows(values_only=True):
      v = [str(x) for x in r if x is not None]
      n += bool(v)
      if v: print(" | ".join(v))
    if n < 2: print("@@sheet '%s' has %d filled row(s)" % (s.title, n))
"""


def bare_formulas(name, path):
  """Formulas saved without a result: a program that reads the workbook sees empty cells (openpyxl writes them so)."""
  import xml.etree.ElementTree as ET
  m, z, n, first = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}", zipfile.ZipFile(path), 0, None
  for part in z.namelist():
    if part.startswith("xl/worksheets/sheet"):
      for c in ET.fromstring(z.read(part)).iter(m + "c"):
        v = c.find(m + "v")
        if c.find(m + "f") is not None and (v is None or not (v.text or "").strip()):
          n += 1
          first = first or c.get("r")
  if n:
    say(name, f"{n} formula cell(s) hold no stored result (first: {first}), so programs that read the file see them as empty. "
        "Store the computed value too: XlsxWriter write_formula(cell, formula, format, value), a LibreOffice headless "
        "recalculation if installed, or plain values")


def child(name, path, kind):
  try:
    r = subprocess.run([sys.executable, "-c", CHILD, path, kind], capture_output=True, text=True, errors="replace", timeout=90)
  except subprocess.TimeoutExpired:
    return
  if r.returncode:
    last = (r.stderr.strip().splitlines() or [f"the reader crashed (exit {r.returncode})"])[-1]
    if "ModuleNotFoundError" in last or "ImportError" in last:
      return  # this container has no reader for the format: nothing can be said
    say(name, f"cannot be used as .{kind}: {last}")
  for line in r.stdout.splitlines():
    if line.startswith("@@"):
      say(name, line[2:])
  if kind == "xlsx":
    err = re.search(r"#(REF|DIV/0|NAME|VALUE|N/A)[!?]?", r.stdout)
    if err:
      say(name, f"contains a cell error {err.group(0)}")
  marks(name, r.stdout)


def step_text(name, text):
  """Syntax of a STEP physical file (IFC) without any library: many containers have no ifcopenshell."""
  if not text.lstrip().startswith("ISO-10303-21;") or "END-ISO-10303-21;" not in text:
    say(name, "is not a complete STEP file (ISO-10303-21; ... END-ISO-10303-21;)")
  bare = re.sub(r"'(?:[^']|'')*'", "''", text)
  wrong = sorted(set(re.findall(r"#(?!\d)\w*", bare)))
  if wrong:
    say(name, f"invalid entity ids {wrong[:6]}: STEP ids are # followed by digits only; the parser crashes on these")
  ids = re.findall(r"#(\d+)\s*=", bare)
  if len(ids) != len(set(ids)):
    say(name, f"{len(ids) - len(set(ids))} entity id(s) are defined twice")
  lost = sorted(set(re.findall(r"#(\d+)", bare)) - set(ids), key=int)
  if lost:
    say(name, f"{len(lost)} referenced entities are never defined, e.g. #{', #'.join(lost[:6])}")


def look(name, path, depth=0):
  size = os.path.getsize(path)
  if size == 0:
    return say(name, "is empty (0 bytes)")
  ext = name.lower().rsplit(".", 1)[-1]
  if ext in ("ifc", "dxf", "pdf", "docx", "xlsx"):
    if ext == "ifc":
      step_text(name, open(path, encoding="utf-8", errors="replace").read())
    if ext == "xlsx":
      try:
        bare_formulas(name, path)
      except Exception:
        pass  # an unreadable workbook is reported by the reader below
    return child(name, path, ext)
  if ext == "zip":
    try:
      z = zipfile.ZipFile(path)
      bad = z.testzip()
    except Exception as e:
      return say(name, f"is not a readable zip: {e!r}")
    if bad:
      say(name, f"corrupt member {bad}")
    files = [i for i in z.infolist() if not i.is_dir()]
    if not files:
      say(name, "archive has no files")
    names = [i.filename for i in files]
    for n in sorted({n for n in names if names.count(n) > 1}):
      say(name, f"member {n} is stored twice")
    if depth == 0:
      for i in files[:80]:
        if i.file_size > 60_000_000:
          continue
        with tempfile.NamedTemporaryFile(suffix="_" + os.path.basename(i.filename)) as t:
          t.write(z.read(i)); t.flush()
          look(f"{os.path.basename(name)}:{i.filename}", t.name, 1)
    return None
  if ext not in ("json", "csv", "md", "txt", "py", "yaml", "yml", "xml", "html", "geojson"):
    return None
  text = open(path, encoding="utf-8-sig", errors="replace").read()
  if ext in ("json", "geojson"):
    try:
      if json.loads(text) in ({}, []):
        say(name, "is an empty JSON value")
    except ValueError as e:
      say(name, f"is not valid JSON: {e}")
  elif ext == "csv":
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if len(rows) < 2:
      say(name, "has no data rows")
    else:
      odd = [i + 1 for i, r in enumerate(rows) if len(r) != len(rows[0])]
      if odd:
        say(name, f"{len(odd)} row(s) do not have the header's {len(rows[0])} columns (first: row {odd[0]})")
  elif ext == "py":
    try:
      compile(text, name, "exec")
    except SyntaxError as e:
      say(name, f"does not compile: {e}")
  if WORK in text:
    say(name, f"refers to the scratch folder {WORK}, which does not exist for the client: make the file self-contained "
        "(embed the data or ship it next to the file)")
  marks(name, text)
  return None


try:
  paths = [p.strip() for p in open(WORK + "/deliverables.txt") if p.strip()]
except OSError:
  paths = []
if not paths:
  say("deliverables.txt", "lists no deliverable: write the absolute path of every deliverable file, one per line")
  # fall back to what the team created since the task started, so that broken files are still found
  try:
    t0 = os.path.getmtime(WORK + "/.start")
    for top in {os.getcwd(), "/output"}:
      for d, _, fs in os.walk(top):
        paths += [os.path.join(d, f) for f in fs if os.path.getmtime(os.path.join(d, f)) > t0
                  and "/output" in d.replace("submission", "output") + "/"]
  except OSError:
    pass
for p in paths:
  if os.path.isdir(p):
    inside = [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs]
    if not inside:
      say(p, "folder is empty")
  else:
    inside = [p]
  for f in inside[:80]:
    if not os.path.isfile(f):
      say(f, "does not exist")
      continue
    try:
      look(f, f)
    except Exception as e:
      say(f, f"could not be opened: {e!r}")
# made-up values usually start in the generator scripts
for f in sorted(os.listdir(WORK)) if os.path.isdir(WORK) else []:
  if f.endswith(".py") and f not in ("gate.py", "checks.py"):
    text = open(os.path.join(WORK, f), errors="replace").read()
    for n, line in enumerate(text.splitlines(), 1):
      if MARK.search(line):
        say(f"script {f} line {n}", "invented or unfinished value (fix it, or delete the script if it is no longer used): " + line.strip())
print("\n".join(problems[:60]))
print("GATE_DONE", len(problems))
