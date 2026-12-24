# The Checker Never Sees the Design

An agent harness for [Physical-Engineering's Last Exam](https://github.com/google-research/ple) (PLE).

One model context designs, a second one checks. The checker works from the same documents, never sees the design, and writes
a program that recomputes every limit from the finished files. Plain programs in the harness then put the check itself on
trial before it may judge anything:

- **Source:** the quoted words of each limit must be found in the documents.
- **Empty hand:** with every deliverable hidden, no check may still say PASS.
- **Contact:** a program that says the same with and without the files never opened them, and goes back.
- **Waiver:** a finding is dropped as a checker error only with a quote that a program finds.

The harness then measures, fixes, keeps the best version, and optimises only when everything mandatory is clean.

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

`artifacts/` is exported by the kit's `eval/run.py`. It was generated with a self-hosted Gemma 4 26B A4B; the entry declares
`google-cloud/gemini-4-neon`, which we could not run ourselves. The write-up gives the details.

Apache-2.0. Built on the PLE developer kit; libraries: openai, websockets, Pillow, pypdfium2, ezdxf, matplotlib, numpy.
