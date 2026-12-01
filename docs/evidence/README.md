# Evidence from real runs

Put here only output that was produced by a real run, unedited. Nothing in this folder may be written by hand.

| File | Produced by | Shows |
| --- | --- | --- |
| `ollama-evidence.txt` | `bash scripts/ollama-evidence.sh` (after `bash scripts/demo-up.sh --with-ollama`) | route, model and guardrail result of each assistant answer in GREEN, AMBER and RED, pod placement, failure count (T010, R6b) |
| `demo-evidence.txt` | `bash scripts/demo-scenario.sh --auto` | placement and mode changes (T004) |

The energy signal in these runs is simulated (`/ops/simulation`); the models in `ollama-evidence.txt` are real.
