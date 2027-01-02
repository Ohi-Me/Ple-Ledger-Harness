# PLE Ledger: design, calculate-first review, measured fixes

An agent harness for [Physical-Engineering's Last Exam](https://github.com/google-research/ple) (PLE).

One model context designs. A second one, with a fresh context, first works out the results from the documents and only then
opens the finished files and compares every entry. Plain programs in the harness open the deliverables, count what is
missing or broken, and undo any fix round that measures worse.

**Optional blind checker** (`PLE_BLIND: "1"`, off here). It works from the documents alone, never sees the design and writes
a test program, which must pass four proofs (source quote, empty hand, contact with the files, waiver with a quote) before
it may judge. In our planted-error test a reader who does its own calculation caught 96 % of the errors with a
120B model (blind program: 79 %); with a 30B model the blind program was better (42 % against 7 %). On the dev tasks
neither has been shown to score higher. The write-up has the numbers.

| File | What it does |
|---|---|
| `serve.py` | Entry point |
| `harness.py` | Phases, proofs, measuring, rollback |
| `prep.py` | Index and text of all documents, inside the task container |
| `gate.py` | Opens the deliverables (IFC, DXF, PDF, DOCX, XLSX, JSON, CSV, ZIP) |
| `prompts.py` | Instructions per phase; no task names, limits or answers |
| `agent_core.py`, `taskbridge.py`, `viewer.py` | Model loop, connection to the task container, drawings as pictures |

## Run

With the PLE developer kit: `uv run python -m kit check <this folder>`, then `uv run python eval/run.py <this folder>`.
The harness contacts no host except the model endpoint, never reads graders or `artifacts/`, and writes full logs only when
`PLE_VERBOSE=1` is set for own dev runs.

## Artifacts

`artifacts/` is exported by the kit's `eval/run.py`. It holds the 15 dev tasks that we could run and grade, generated with a self-hosted
Gemma 4 26B A4B (six hours per task, `PLE_BLIND: "0"`) at commit `0c1f917c1d693c2883ca3988ec4b852420d68e5b`. Two things changed
after it: a phase that is already running now stops before the evaluation's limit of 100 M tokens per task (`TOKEN_STOP` in
`agent_core.py`; none of the runs came near it), and `submission.yaml` asks for the reasoning level `xhigh`, the strongest of Gemini 4
Neon.

All our dev runs, the artifacts included, used settings for a small server instead of those in `submission.yaml`:
`REASONING_EFFORT=medium`, `COMPACT_AT_TOKENS=50000`, `MAX_OUTPUT_TOKENS=16000`. The entry uses `xhigh` and the defaults, 150,000 and
32,000. The entry declares `google-cloud/gemini-4-neon`, which we could not run ourselves.
The write-up gives the details.

## Evidence

[`evidence/`](evidence/) holds our own test bench, every result behind the write-up and the tests of the harness. The harness never reads it.

Apache-2.0. Built on the PLE developer kit; libraries: openai, websockets, Pillow, pypdfium2, ezdxf, matplotlib, numpy.
