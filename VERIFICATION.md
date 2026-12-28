# Release verification · 28 December 2026

Baseline 1f604f8. Scope is a local Level 2 build using team-generated snapshots. No production or organizer test inputs were available.

| Gate | Evidence | Boundary |
|---|---|---|
| 1. Intake | CSV, ZIP, combined JSON, structured log, masked free text and fresh SQLite captures tested | Requires typed evidence or explicit provider bindings |
| 2. Diagnosis | Successful-job quarantine test, generic threshold, unknown measurement, contradictions and selected retries | Local model response and failure mocked. No installed model used |
| 3. Remediation | 19 policy entries match 19 predicates. Release validates mandatory fields in 21 plans | Coverage and completeness do not establish expert correctness |
| 4. Verification | Rechecked predicates, rejected altered proposal, verified 77 input rows with 20 excess joins | Numerical projection only. No change or live replay |
| 5. Review | Durable decisions, concurrent conflict, stale snapshot, returned versions, revised bundle, false alarm and no-effect checks | Local aliases only |
| 6. Safety | Denied requests and source invariance tested. A Windows filesystem symlink test skipped | Not an independent security assessment |
| 7. Studio | Automated Chrome at 1366 and 390 CSS pixels, limited budget, send back, approval, reload, downloads, upload and rejection | Edge test launch failed. Chrome passed. Public demo remains Level 1 |

Python 3.12.10 on Windows. unittest discovered 100 tests, 99 passed, one skipped. The optional local model tests use simulated Ollama responses. No personal or customer data used. A separate rehearsal processed a fresh 92-row synthetic SQLite batch with 115 rows after the join. A three-read return became a high-confidence diagnosis in 11 reads. Approval remained applied=false.

All 25 Level 2 methods passed. New regression coverage exercises missing transfer references, mismatched effects, source and filter provenance, altered clearances, changed stored inputs, input formats and narrative text. The HTTP flow also includes malformed CSV. The 19 positive mechanism checks use synthetic 81-row inputs derived from the predicates. These check internal consistency. They cannot independently validate business rules.

See [usage totals](examples/level2/usage.json), [test log](docs/drishti/level2-tests.txt) and [Chrome checks](docs/drishti/level2-browser.txt).

## Reproducible metrics

| Suite | Adaptive | Fixed | Latest attempt |
|---|---:|---:|---:|
| Original, budget 50 | 14/14 | 14/14 | 12/14 |
| Frozen challenge, budget 50 | 20/21 | 20/21 | 13/21 |
| Frozen challenge, budget 12 | 19/21 | 18/21 | 13/21 |
| SQLite exact, budget 50 | 8/8 | 8/8 | 8/8 |
| Evidence probes exact, budget 50 | 20/20 | 20/20 | 18/20 |

The latest-attempt baseline also produced six unsupported SQLite results despite matching labels. Adaptive had zero unsupported results in both strict suites. The untyped healthy alert remains unresolved. Original and frozen suites score status and family. Strict suites score rule, run and asset and separately check supporting evidence. Neither score evaluates generated fixes.

## What remains external

The judges' schema, unseen cases and venue rules must be checked when available. The optional model, authenticated multi-user deployment and an actual production environment were not verified. No execution or live remediation exists. A live presentation and organizer submission remain team actions. See README.md, USAGE.md and DEMO.md.
