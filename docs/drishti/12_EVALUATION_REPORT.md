
# Level 1 evaluation | 24 December 2026

Run python refresh.py from the repository root on a clean working copy. The generated directory contains per-case JSON and HTML, tests.txt, benchmark.txt, strict_evaluation.jsonl and budget_sweep.json. Windows Python 3.12.10 ran 75 tests, 74 passed and symlink creation was unavailable. Adaptive status and family matches were 14/14 original and 20/21 frozen at 50 reads. At 12 reads adaptive matched 19/21 frozen versus 18/21 fixed, with the same total reads. The healthy untyped challenge remains unresolved. Strict adaptive checks matched all eight SQLite and 20 probe cases. These synthetic cases do not estimate production accuracy. See USAGE.md for scope and costs.

## Investigation Studio | 24 December 2026

Branch `frontend/investigation-studio` adds a local web client on port 8770. The investigation engine remains unchanged. Browser checks covered the Blender lens, case switching, diagnosis citations, timeline, evidence and mobile layout. A clean extraction returned 63 reports with 631 total tool calls, respected the three-read limit for sample 12 and identified the transient breach in the recovery sequence. The Python suite passed 74 tests with one skip. These checks cover the bundled fixtures only.

## Level 2 | 27 December 2026

See ../../VERIFICATION.md, level2-strict.txt and level2-benchmark.txt. The 63 current review exports are separate from the archived Level 1 reports.

## 28 December 2026 | Level 2 rerun

99 tests passed, one Windows symlink test skipped. Chrome passed at widths 1366 and 390. At 50 reads, adaptive matched 14/14 original, 20/21 challenge, 8/8 SQLite and 20/20 evidence probes. The 63 packages contain 21 proposed plans across 20 cases, 4 no-change recommendations and 39 requests for further investigation. These are synthetic checks, with no expert grading of the plans. See VERIFICATION.md and USAGE.md in the project root.

## 29 December 2026 · Local 2.1 changes

See VERIFICATION.md for the rerun. test_workflow.py exercises a fresh local Git repository, SQL history, configuration, application log, synthetic monitoring export and a real HTTP decision loop. Test data and expected results stay outside the investigator.

## 29 December 2026 | GPU planning trial

See [Windows GPU review](../../GPU_REVIEW.md). Model changed 2/42 selections per budget. No measured gain in accuracy or read count.

## 2 January 2027 | Local review build

See the [local verification notes](../../VERIFICATION.md) for Windows results. test_adapters.py covers exact SLA and both breach directions. test_planning2.py checks bounded preloading and failures. test_recommend2.py challenges the verifier even when the generator returns the same invalid plan. Synthetic tests provide no evidence of real-world recovery or organizer acceptance.
