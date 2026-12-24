
# Level 1 evaluation | 24 December 2026

Run python refresh.py from the repository root on a clean working copy. The generated directory contains per-case JSON and HTML, tests.txt, benchmark.txt, strict_evaluation.jsonl and budget_sweep.json. Windows Python 3.12.10 ran 75 tests, 74 passed and symlink creation was unavailable. Adaptive status and family matches were 14/14 original and 20/21 frozen at 50 reads. At 12 reads adaptive matched 19/21 frozen versus 18/21 fixed, with the same total reads. The healthy untyped challenge remains unresolved. Strict adaptive checks matched all eight SQLite and 20 probe cases. These synthetic cases do not estimate production accuracy. See USAGE.md for scope and costs.
