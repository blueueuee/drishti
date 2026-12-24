
# Level 1 evaluation | 24 December 2026

Run python refresh.py from the repository root on a clean working copy. The generated directory contains per-case JSON and HTML, tests.txt, benchmark.txt, strict_evaluation.jsonl and budget_sweep.json. Windows Python 3.12.10 ran 75 tests, 74 passed and symlink creation was unavailable. Adaptive status and family matches were 14/14 original and 20/21 frozen at 50 reads. At 12 reads adaptive matched 19/21 frozen versus 18/21 fixed, with the same total reads. The healthy untyped challenge remains unresolved. Strict adaptive checks matched all eight SQLite and 20 probe cases. These synthetic cases do not estimate production accuracy. See USAGE.md for scope and costs.

## Investigation Studio | 24 December 2026

Branch `frontend/investigation-studio` adds a local web client on port 8770. The investigation engine remains unchanged. Browser checks covered the Blender lens, case switching, diagnosis citations, timeline, evidence and mobile layout. A clean extraction returned 63 reports with 631 total tool calls, respected the three-read limit for sample 12 and identified the transient breach in the recovery sequence. The Python suite passed 74 tests with one skip. These checks cover the bundled fixtures only.
