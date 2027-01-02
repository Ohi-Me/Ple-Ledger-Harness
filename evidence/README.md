# Evidence for the write-up

Nothing here is used by the harness. No competition material: the nine bench projects are our own.

| Folder | Content | Recompute |
|---|---|---|
| `bench/` | Nine projects with graders and proofs, the planted-error test, the runner | |
| `results/plant1`, `results/plantqwen` | Planted errors, 32 Nemotron and 18 Qwen runs (`plant0` is the trial) | `python summarise_plant.py ../results/plant1` |
| `results/full1` | Six projects designed from scratch, with and without the blind checker, 72 runs | `python summarise.py ../results/full1` |
| `results/open35` | The same six projects with the reviewer only, 30B model | `python summarise.py ../results/open35` |
| `results/plantclosing1`, `results/plantclosing2` | Review of the last cost-saving round: planted changes, first and second wording. It missed our limit for false alarms and is not in the entry; the code is `bench/closing_review.patch` | `python summarise_closing.py ../results/plantclosing2` |
| `results/closing1` | The same review inside full runs. It says nothing about its use: the cost-saving round changed no file in them | |
| `results/dev_runs.csv` | Every dev-task run behind the write-up: score, minutes, tokens, and whether the harness itself had nothing left to fix (67 of the 122 graded rows without a note). Numbers only, no grader output | |
| `tests/` | The harness against a scripted model, seven modes (an eighth, `closing`, needs the patch) | |

Run the scripts inside `bench/`. Scores of judged dev tasks come from a local Gemma 4 26B and compare only with each other.
