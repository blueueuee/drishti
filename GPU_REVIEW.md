# Local Qwen planning trial | 29 December 2026

Keep the symbolic planner as the default. Qwen produced usable evidence selections on this laptop but added latency without improving measured outcomes. Use the optional mode to demonstrate planning and contrast the verified outcomes. Never present a proposed plan as an executed fix.

## Reproduce from the project root

Use Python 3.12, a running local Ollama with qwen3:4b installed, and synthetic data. No cloud model or API key is needed.

    python gpu_eval.py --model qwen3:4b --budget 50
    python gpu_eval.py --model qwen3:4b --budget 8
    python server.py --model qwen3:4b --open

For the live demo, run `python producer.py fanout --rows 92` separately, choose Investigate and Capture latest batch, then follow HARDENING.md. In Approval expand How Drishti checked this. Check the accepted choices and source. Use Download reports and Trace for read_number, default_source and refs. A successful diagnosis alone cannot establish model involvement. A fallback or zero-call run must be identified as such. Restart without --model for offline symbolic operation.

For automated Chrome checks install Playwright 1.62.1 for Node and use Chrome on Windows. Set QA_PYTHON to the desired interpreter and NODE_PATH to the directory containing playwright if installed separately. Run `node qa_studio.cjs` without QA_MODEL, then repeat with `$env:QA_MODEL='qwen3:4b'` in PowerShell. The test uses a disposable journal and separate synthetic database. It requires at least one model-selected read in the assisted approval trace.

## Evidence

The original 82a2b4a planner made no usable selections in four Qwen runs (F1, F6, F9, F3 from test_independent, seed 32 without noise). Two calls hit approximately eight seconds without token counts and two returned 96 output tokens without a valid choice. Symbolic fallback diagnosed all four.

The revised planner requests one permitted source and hypothesis per call using a JSON schema, think=false, seed 41, temperature 0 and at most 96 generated tokens. The app independently validates the pair. The maximum remains two calls, eight seconds each within twelve seconds total. Registered candidate IDs derived from previously retrieved, scoped effect fields are leads only. Receipt hint_refs identify the underlying records. Prompt, schema, timing, counts and failure categories accompany the advisor output. Unavailable token counts remain unknown.

Windows, Python 3.12.10, RTX 4060 Laptop GPU, driver 610.91, Ollama 0.40.26, qwen3:4b Q4_K_M, digest 359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7. Ollama reported 3,175,004,241 bytes resident on GPU with a 4096-token context. Measurements use a warm service. One pass per budget in fixed, adaptive, assisted order per case. Times cover investigation and plan verification, excluding setup, UI and uploads. They are descriptive, not controlled throughput estimates.

| Budget | Planner | Expected outcomes | Evidence reads | Median ms | Calls | Tokens |
|---|---|---:|---:|---:|---:|---:|
| 50 | Fixed | 25/25 | 223 | 23.2 | 0 | 0 |
| 50 | Adaptive | 25/25 | 223 | 15.0 | 0 | 0 |
| 50 | Assisted | 25/25 | 223 | 804.9 | 42 | 14704 |
| 8 | Fixed | 12/25 | 180 | 19.6 | 0 | 0 |
| 8 | Adaptive | 12/25 | 180 | 14.1 | 0 | 0 |
| 8 | Assisted | 12/25 | 180 | 803.2 | 42 | 14662 |

See [50 reads](verification/gpu50.jsonl) and [8 reads](verification/gpu8.jsonl). Nine team-authored domain examples plus sixteen new variants cover saturation, duplicate counts, HTTP 504 and a custom drift score. The last four groups each include a breach, a late control, missing effect and a healthy boundary. Positive cases require the right family and a plan, deferrals require missing evidence and no plan, clearances require a false alarm and No change. These are synthetic regression cases, not independent organizer scores or a grading of repair efficacy.

Per budget, 21 cases used two calls each, four healthy cases needed none. All 42 calls selected valid reads. Two changed the default order (drift breach and late-control variants). No fallback in the measured runs. A separate unavailable-tag check returned a local HTTP error and one fallback with unknown tokens, preserving the verified F6 diagnosis. No real repair was performed. At eight reads all 13 positive cases requested more evidence. Use 50 for the demo.

## Regression and outstanding work

163 Python tests passed, one Windows symlink test skipped. All 120 generated checks, 63 package checks and both Chrome widths (1366, 390) passed. Rehearsal covered 92 input rows, 115 joined rows, a three-read return, approval on the revised review, reload, JSON, HTML and trace downloads, unchanged source bytes, healthy clearance and rejection. Frozen adaptive score remained 20/21 at 50 reads and 19/21 at 12. Strict SQLite 8/8 and evidence probes 20/20 with zero unsupported adaptive findings.

The original ZIP and model trial files are historical. The organizer adapter depends on the actual input contract. Confirm eligibility and rehearse the live presentation with the team. Use only masked or synthetic data.
