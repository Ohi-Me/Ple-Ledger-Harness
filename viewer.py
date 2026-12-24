# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Turns project drawings into images a vision model can read, and PDFs into text.

Runs on the harness side (the task containers often have no PDF or image library). Files come through the task bridge.
`render()` returns PNG/JPEG bytes for a picture, one PDF page or a DXF drawing, optionally zoomed to a region.
"""
from __future__ import annotations

import asyncio
import base64
import io
import os
import sys
import tempfile

MAX_SIDE = int(os.environ.get("PLE_IMAGE_SIDE", "1568"))  # longest side sent to the model, in pixels
MAX_BYTES = 3_500_000  # larger pictures go out as JPEG
IMAGE_EXT = {"png", "jpg", "jpeg", "gif", "bmp", "tif", "tiff", "webp"}
RENDER_SEC = 90
CHUNK = 9_000_000  # the bridge returns at most 10 MB per read


def clean_region(region) -> tuple[float, float, float, float] | None:
  """[left, top, right, bottom] as fractions; None for the whole picture. Percent values (0-100) are accepted."""
  if not region:
    return None
  r = [float(x) for x in region]
  if len(r) != 4:
    raise ValueError("region needs 4 numbers: left, top, right, bottom (fractions from 0 to 1)")
  if max(r) > 1.0:
    if max(r) > 100.0:
      raise ValueError("region is given in fractions from 0 to 1, not in pixels")
    r = [x / 100 for x in r]
  left, top, right, bottom = (min(max(x, 0.0), 1.0) for x in r)
  if right - left < 0.01 or bottom - top < 0.01:
    raise ValueError("region is empty: right must be larger than left, and bottom larger than top")
  return left, top, right, bottom


def _encode(img) -> tuple[bytes, str]:
  img.thumbnail((MAX_SIDE, MAX_SIDE))
  if img.mode not in ("RGB", "L"):
    # transparent drawings go on white paper, not on black
    if "A" in img.getbands() or "transparency" in img.info:
      from PIL import Image  # pylint: disable=g-import-not-at-top
      img = img.convert("RGBA")
      paper = Image.new("RGBA", img.size, "white")
      paper.alpha_composite(img)
      img = paper
    img = img.convert("RGB")
  out = io.BytesIO()
  img.save(out, "PNG")
  if out.tell() <= MAX_BYTES:
    return out.getvalue(), "image/png"
  out = io.BytesIO()
  img.convert("RGB").save(out, "JPEG", quality=88)
  return out.getvalue(), "image/jpeg"


def render_bytes(data: bytes, ext: str, page: int, region) -> tuple[bytes, str, str]:
  """(picture, mime type, description). Runs in a child process: bad files must not take the harness down."""
  from PIL import Image  # pylint: disable=g-import-not-at-top
  Image.MAX_IMAGE_PIXELS = 400_000_000
  box = clean_region(region)
  if ext == "pdf":
    import pypdfium2  # pylint: disable=g-import-not-at-top
    doc = pypdfium2.PdfDocument(data)
    n = len(doc)
    if not 1 <= page <= n:
      raise ValueError(f"page {page} does not exist: the PDF has {n} page(s)")
    p = doc[page - 1]
    w, h = p.get_size()
    left, top, right, bottom = box or (0.0, 0.0, 1.0, 1.0)
    scale = min(MAX_SIDE / max((right - left) * w, (bottom - top) * h), 12.0)
    # crop = what is trimmed off each side in PDF points (left, bottom, right, top): zooming keeps full sharpness
    img = p.render(scale=scale, crop=(left * w, (1 - bottom) * h, (1 - right) * w, top * h)).to_pil()
    what = f"page {page} of {n}, sheet {w / 72:.1f} x {h / 72:.1f} in"
  elif ext == "dxf":
    import matplotlib  # pylint: disable=g-import-not-at-top
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # pylint: disable=g-import-not-at-top
    from ezdxf import recover  # pylint: disable=g-import-not-at-top
    from ezdxf.addons.drawing import Frontend, RenderContext  # pylint: disable=g-import-not-at-top
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend  # pylint: disable=g-import-not-at-top
    with tempfile.NamedTemporaryFile(suffix=".dxf", delete=False) as t:
      t.write(data)
    try:
      doc, _ = recover.readfile(t.name)
    finally:
      os.unlink(t.name)
    fig = plt.figure(figsize=(12, 9), dpi=130)
    ax = fig.add_axes([0, 0, 1, 1])
    Frontend(RenderContext(doc), MatplotlibBackend(ax)).draw_layout(doc.modelspace(), finalize=True)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    if box:
      left, top, right, bottom = box
      ax.set_xlim(x0 + left * (x1 - x0), x0 + right * (x1 - x0))
      ax.set_ylim(y1 - bottom * (y1 - y0), y1 - top * (y1 - y0))
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=ax.get_facecolor())
    img = Image.open(io.BytesIO(buf.getvalue()))
    what = f"model space, x {x0:.1f} to {x1:.1f}, y {y0:.1f} to {y1:.1f} drawing units"
  else:
    img = Image.open(io.BytesIO(data))
    img.load()
    w, h = img.size
    if box:
      left, top, right, bottom = box
      img = img.crop((int(left * w), int(top * h), max(int(right * w), int(left * w) + 1),
                      max(int(bottom * h), int(top * h) + 1)))
      # a small crop is enlarged so that fine lettering stays readable
      k = min(MAX_SIDE / max(img.size), 3.0)
      if k > 1.2:
        img = img.convert("RGB").resize((int(img.size[0] * k), int(img.size[1] * k)), Image.LANCZOS)
    what = f"{w} x {h} pixels"
  out, mime = _encode(img)
  return out, mime, what + (f", region {[round(x, 3) for x in box]}" if box else "")


def pdf_text(data: bytes, max_pages: int = 400) -> str:
  """Plain text of a PDF with page marks, for containers that have no PDF reader."""
  import pypdfium2  # pylint: disable=g-import-not-at-top
  doc, parts = pypdfium2.PdfDocument(data), []
  for i in range(min(len(doc), max_pages)):
    text = doc[i].get_textpage().get_text_bounded().replace("\r\n", "\n")
    parts.append(f"=== page {i + 1} of {len(doc)} ===\n{text}")
  return "\n".join(parts)


async def fetch(session, path: str, limit: int = 60_000_000) -> bytes:
  """A file of any size through the bridge (its read_file stops at 10 MB)."""
  result = await session.read_result(path)
  if not result.get("ok"):
    raise ValueError(result.get("error") or f"{path} could not be read")
  if not result.get("truncated"):
    return base64.b64decode(result["content_b64"])
  size = int(result.get("size") or 0)
  if size > limit:
    raise ValueError(f"{path} is {size} bytes: too large to view")
  data, tmp = b"", "/tmp/ple_docs/.part"
  while len(data) < size:
    r = await session.exec(f"mkdir -p /tmp/ple_docs && tail -c +{len(data) + 1} -- '{path}' | head -c {CHUNK} > {tmp}",
                           timeout_sec=120)
    part = await session.read_file(tmp)
    if r.get("exit_code") or not part:
      raise ValueError(f"{path} could not be read completely")
    data += part
  return data


async def _child(mode: str, data: bytes, *args: str) -> bytes:
  """Runs this module on `data` in a separate process and returns its output."""
  proc = await asyncio.create_subprocess_exec(
      sys.executable, os.path.abspath(__file__), mode, *args, stdin=asyncio.subprocess.PIPE,
      stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
  try:
    out, err = await asyncio.wait_for(proc.communicate(data), RENDER_SEC)
  except asyncio.TimeoutError:
    proc.kill()
    raise ValueError(f"the file took longer than {RENDER_SEC} s to open") from None
  if proc.returncode:
    raise ValueError((err.decode("utf-8", "replace").strip().splitlines() or ["the file could not be opened"])[-1])
  return out


async def render(session, path: str, page: int = 1, region=None) -> tuple[str, str]:
  """(data URI, description) of a drawing in the task container."""
  ext = path.lower().rsplit(".", 1)[-1]
  if ext not in IMAGE_EXT | {"pdf", "dxf"}:
    raise ValueError("view_image opens png, jpg, gif, bmp, tif, webp, pdf and dxf files; read other files with bash")
  clean_region(region)  # a wrong region is reported before anything is fetched
  data = await fetch(session, path)
  spec = ",".join(str(float(x)) for x in region) if region else ""
  out = await _child("render", data, ext, str(int(page or 1)), spec)
  head, body = out.split(b"\n", 1)
  mime, what = head.decode("utf-8").split("\t", 1)
  return f"data:{mime};base64,{base64.b64encode(body).decode()}", what


async def extract_pdf(session, path: str) -> str:
  return (await _child("text", await fetch(session, path))).decode("utf-8", "replace")


if __name__ == "__main__":
  raw = sys.stdin.buffer.read()
  if sys.argv[1] == "text":
    sys.stdout.buffer.write(pdf_text(raw).encode("utf-8", "replace"))
  else:
    pic, kind, info = render_bytes(raw, sys.argv[2], int(sys.argv[3]),
                                   [float(x) for x in sys.argv[4].split(",")] if sys.argv[4] else None)
    sys.stdout.buffer.write(f"{kind}\t{info}\n".encode() + pic)
