# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Indexes the project folder and turns every document into searchable text. Runs INSIDE the task container.

Costs no model tokens. Needs only the python standard library and uses better readers when the container has them.
Writes /tmp/ple_docs/index.md (one line per file) and /tmp/ple_docs/text/<path>.txt. PDFs that cannot be read here are
listed as "NEED_PDF <path>" so that the harness can extract them on its side. It knows nothing about any task.
"""
import csv, io, os, re, shutil, struct, subprocess, sys, time, zipfile
import xml.etree.ElementTree as ET

OUT = "/tmp/ple_docs"
LIMIT_SEC = float(sys.argv[1]) if len(sys.argv) > 1 else 150
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "site-packages"}
TEXT_EXT = {"txt", "md", "csv", "tsv", "json", "xml", "yaml", "yml", "py", "html", "htm", "eml", "ini", "cfg", "log", "geojson",
            "tex", "rst", "toml", "sql", "inp", "dat", "m", "r", "js", "css", "sh", "kml", "gml", "std", "rtf"}
REVISION = re.compile(r"\b(superseded|void(?:ed)?|obsolete|not for construction|for construction|issued for \w+|preliminary|draft|"
                      r"addendum(?: no\.?)? ?\w*|rev(?:ision)?\.? ?[A-Z0-9]{1,3}\b|as[- ]built|supersedes)\b", re.I)
start = time.time()
need_pdf, rows = [], []


def left():
  return LIMIT_SEC - (time.time() - start)


def squeeze(s, n):
  return re.sub(r"\s+", " ", s).strip()[:n]


def pdf(path):
  if shutil.which("pdftotext"):
    r = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, timeout=max(5, min(60, left())))
    if r.returncode == 0:
      pages = r.stdout.decode("utf-8", "replace").rstrip("\f").split("\f")
      return "\n".join(f"=== page {i} of {len(pages)} ===\n{p}" for i, p in enumerate(pages, 1)), len(pages)
  try:
    import fitz
    d = fitz.open(path)
    return "\n".join(f"=== page {i} of {len(d)} ===\n{p.get_text()}" for i, p in enumerate(d, 1)), len(d)
  except ImportError:
    pass
  try:
    import pypdfium2
    d = pypdfium2.PdfDocument(path)
    return "\n".join(f"=== page {i + 1} of {len(d)} ===\n{d[i].get_textpage().get_text_bounded()}" for i in range(len(d))), len(d)
  except ImportError:
    pass
  try:
    from pypdf import PdfReader
    d = PdfReader(path).pages
    return "\n".join(f"=== page {i} of {len(d)} ===\n{p.extract_text() or ''}" for i, p in enumerate(d, 1)), len(d)
  except ImportError:
    need_pdf.append(path)
    return "", None


def docx(path):
  z, w = zipfile.ZipFile(path), "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
  parts = ["word/document.xml"] + sorted(n for n in z.namelist() if re.match(r"word/(header|footer|footnotes|comments)\d*\.xml", n))
  out = []
  for part in parts:
    if part not in z.namelist():
      continue
    if part != "word/document.xml":
      out.append(f"--- {part} ---")
    root = ET.fromstring(z.read(part))
    in_table = {id(p) for t in root.iter(w + "tbl") for p in t.iter(w + "p")}
    def line(p):
      return "".join(t.text or ("\t" if t.tag == w + "tab" else "") for t in p.iter() if t.tag in (w + "t", w + "tab", w + "delText"))
    for el in root.iter():
      if el.tag == w + "p" and id(el) not in in_table:
        out.append(line(el))
      elif el.tag == w + "tr":
        out.append(" | ".join(" ".join(line(p) for p in c.iter(w + "p")) for c in el.findall(w + "tc")))
  return "\n".join(out), None


def xlsx(path):
  """Every filled cell with its address, value and formula, so that a source can be cited as sheet!cell."""
  z = zipfile.ZipFile(path)
  m = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
  r = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
  shared = []
  if "xl/sharedStrings.xml" in z.namelist():
    shared = ["".join(t.text or "" for t in si.iter(m + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(m + "si")]
  rel = {e.get("Id"): e.get("Target") for e in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
  out, n = [], 0
  for s in ET.fromstring(z.read("xl/workbook.xml")).iter(m + "sheet"):
    n += 1
    target = rel.get(s.get(r + "id"), "").lstrip("/")
    target = target if target.startswith("xl/") else "xl/" + target
    out.append(f"=== sheet {s.get('name')} {'(hidden) ' if s.get('state') else ''}===")
    if target not in z.namelist():
      continue
    for row in ET.fromstring(z.read(target)).iter(m + "row"):
      cells = []
      for c in row.iter(m + "c"):
        v, f, t = c.find(m + "v"), c.find(m + "f"), c.get("t")
        text = v.text if v is not None else "".join(x.text or "" for x in c.iter(m + "t"))
        if t == "s" and text:
          text = shared[int(text)]
        if text or f is not None:
          cells.append(f"{c.get('r')}={text or ''}" + (f" [={f.text}]" if f is not None and f.text else ""))
      if cells:
        out.append(" | ".join(cells))
  return "\n".join(out), n


def pptx(path):
  z = zipfile.ZipFile(path)
  names = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n).group()))
  a = "{http://schemas.openxmlformats.org/drawingml/2006/main}t"
  return "\n".join(f"=== slide {i} ===\n" + "\n".join(t.text or "" for t in ET.fromstring(z.read(n)).iter(a))
                   for i, n in enumerate(names, 1)), len(names)


def dxf(path):
  """Texts, dimensions and block names with layer and position, plus entity counts, without any CAD library."""
  text = open(path, encoding="utf-8", errors="replace").read()
  lines = text.splitlines()
  pairs = [(lines[i].strip(), lines[i + 1]) for i in range(0, len(lines) - 1, 2)]
  out, count, ent, inside = [], {}, None, False
  def close(e):
    if not e:
      return
    kind, g = e
    layer = g.get("8", ["?"])[0].strip()
    count[(layer, kind)] = count.get((layer, kind), 0) + 1
    words = "".join(g.get("3", []) + g.get("1", [])) if kind in ("TEXT", "MTEXT", "ATTRIB", "DIMENSION") else g.get("2", [""])[0] if kind == "INSERT" else ""
    if kind == "DIMENSION":
      words = (words + " measured=" + g.get("42", ["?"])[0]).strip()
    if words:
      words = re.sub(r"\\P", " / ", re.sub(r"\\[A-Za-z][^;\\]*;|[{}]", "", words))
      out.append(f"{kind} [{layer}] ({g.get('10', ['?'])[0].strip()}, {g.get('20', ['?'])[0].strip()}): {squeeze(words, 400)}")
  for code, value in pairs:
    if code == "0":
      close(ent); ent = None
      v = value.strip()
      if v == "SECTION":
        inside = None
      elif v == "ENDSEC":
        inside = False
      elif inside:
        ent = (v, {})
    elif code == "2" and inside is None:
      inside = value.strip() == "ENTITIES"
    elif ent:
      ent[1].setdefault(code, []).append(value)
  close(ent)
  table = "\n".join(f"{l} | {k} | {n}" for (l, k), n in sorted(count.items()))
  return f"=== entity counts: layer | type | number ===\n{table}\n=== texts, dimensions and blocks: type [layer] (x, y): text ===\n" + "\n".join(out), sum(count.values())


def ifc(path):
  text = open(path, encoding="utf-8", errors="replace").read()
  count = {}
  for t in re.findall(r"#\d+\s*=\s*([A-Z0-9_]+)\s*\(", text):
    count[t] = count.get(t, 0) + 1
  schema = re.search(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)'", text)
  named = re.findall(r"#\d+\s*=\s*(IFC(?:SPACE|WALL|SLAB|COLUMN|BEAM|DOOR|FLOWSEGMENT|BUILDING|SITE|STOREY|ELEMENT)\w*)\s*\('[^']*',[^,]*,'([^']*)'", text)
  return (f"schema {schema.group(1) if schema else '?'}\n=== entity counts ===\n" + "\n".join(f"{k} {n}" for k, n in sorted(count.items()))
          + "\n=== named elements ===\n" + "\n".join(f"{a} {b}" for a, b in named[:3000])), sum(count.values())


def image(path):
  with open(path, "rb") as f:
    b = f.read(65536)
  if b[:8] == b"\x89PNG\r\n\x1a\n":
    return "%d x %d px" % struct.unpack(">II", b[16:24])
  if b[:2] == b"\xff\xd8":
    i = 2
    while i + 9 < len(b):
      if b[i] != 0xFF:
        break
      if b[i + 1] in (0xC0, 0xC1, 0xC2):
        return "%d x %d px" % struct.unpack(">HH", b[i + 5:i + 9])[::-1]
      i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
  return ""


READERS = {"pdf": pdf, "docx": docx, "docm": docx, "xlsx": xlsx, "xlsm": xlsx, "pptx": pptx, "dxf": dxf, "ifc": ifc}
UNITS = {"pdf": "pages", "xlsx": "sheets", "xlsm": "sheets", "pptx": "slides", "dxf": "entities", "ifc": "entities"}
IMAGES = {"png", "jpg", "jpeg", "gif", "bmp", "tif", "tiff", "webp"}


def main():
  shutil.rmtree(OUT, ignore_errors=True)
  os.makedirs(OUT + "/text")
  top = os.getcwd()
  files = []
  for d, sub, fs in os.walk(top):
    sub[:] = sorted(s for s in sub if s not in SKIP_DIRS)
    # a task that works in / must not index the operating system
    if d == "/":
      sub[:] = [s for s in sub if s not in ("proc", "sys", "dev", "usr", "lib", "lib64", "bin", "sbin", "etc", "var", "run", "boot", "root", "tmp", "opt")]
    files += [os.path.join(d, f) for f in sorted(fs)]
    if len(files) > 4000:
      break
  done = skipped = 0
  for p in files:
    try:
      size = os.path.getsize(p)
    except OSError:
      continue
    ext, note, text, n = p.lower().rsplit(".", 1)[-1], "", "", None
    if left() < 5:
      skipped += 1
      rows.append((p, ext, size, "not indexed (time limit)", ""))
      continue
    try:
      if ext in READERS and size < 80_000_000:
        text, n = READERS[ext](p)
      elif ext in IMAGES:
        note = image(p) + " picture: use view_image"
      elif (ext in TEXT_EXT or "." not in os.path.basename(p)) and size < 20_000_000:
        raw = open(p, "rb").read()
        if b"\0" not in raw[:4096]:
          text = raw.decode("utf-8", "replace")
          n = text.count("\n") + 1
          note = f"{n} lines"
    except Exception as e:
      note = f"could not be read: {type(e).__name__}: {squeeze(str(e), 80)}"
    if n is not None and ext in UNITS:
      note = f"{n} {UNITS[ext]}"
    if ext == "pdf" and n and len(text.strip()) < 60 * n + 40:
      note += ", scanned or drawn (almost no text): use view_image"
    if text.strip() and ext not in ("txt", "md", "csv", "json", "py", "yaml", "yml", "xml", "tsv"):
      q = f"{OUT}/text/{os.path.relpath(p, '/')}.txt"
      os.makedirs(os.path.dirname(q), exist_ok=True)
      with open(q, "w", encoding="utf-8") as f:
        f.write(text)
    cues = sorted({squeeze(c, 30).lower() for c in REVISION.findall(os.path.basename(p) + "\n" + text[:6000])})[:5]
    body = re.sub(r"=== [^\n]* ===", " ", text)
    rows.append((p, ext, size, note, ("; ".join(cues) + " | " if cues else "") + squeeze(body, 110)))
    done += 1
  rel = lambda p: os.path.relpath(p, top) if top != "/" else p
  with open(OUT + "/index.md", "w", encoding="utf-8") as f:
    f.write(f"# File index of {top} ({len(rows)} files). Extracted text: {OUT}/text{top if top != '/' else ''}/<file>.txt\n"
            "file | bytes | content | revision cues and first words\n")
    for p, ext, size, note, head in rows:
      f.write(f"{rel(p)} | {size} | {note} | {head}\n")
  for p in need_pdf:
    print("NEED_PDF", p)
  print(f"PREP_DONE files={len(rows)} read={done} skipped={skipped} sec={time.time() - start:.0f}")


main()
