# Drishti Level 2 · independent review of 83c92d7

29 December 2026 · Team JUPYTER · T11 and T12 under review

## Reproduce the candidate

Use a fresh extraction with Python 3.12 and Git installed. From the source root run the commands below. Use a private directory outside all evidence for any persistent journal. The demo represents synthetic incidents. Approval records a decision and cannot apply the proposal.

    python -m unittest discover
    python benchmark.py
    python audit_eval.py
    python verify_release.py
    python server.py --open

In Studio run a case at three reads, request reinvestigation at 50, open the evidence and decide. Start a separate case to reject. Approval must stay unapplied after reload. For a fresh batch, separately run python producer.py fanout --rows 92 and choose Capture latest batch. Only capture closed, stable SQLite snapshots. Export live WAL sources independently before capture. The agent rejects active sidecars, views and changes during reads. Never delete sidecars to force acceptance.

## Findings and corrections

- The timing regressions in test_independent.py exposed two false high-confidence diagnoses. A later setting or revision cannot explain an earlier failure. Diagnosis and proposal verification now check the timing of the control against the triggering measurement.
- A proposal could omit contradictory records already retrieved. Verification now checks the surrounding run, transfer, selection, revision and metric evidence. High severity excludes waiting from eligible strategies.
- Eight isolated SQLite experiments evaluated join projections and restored the original baseline. An equal-count counterexample demonstrates why keyed values also need validation. The test harness owns synthetic tables. The application executes no repair. Remaining playbooks lack equivalent recovery experiments.
- SQLite read-only connections could create sidecars. Capture uses immutable standalone files and rejects unstable snapshots. Configured sources share alias collision checks. Suspicious instructions leave a warning even when their text is discarded. Detection is heuristic. Keep a private stable DRISHTI_ALIAS_KEY and never use personal data in the demo.

## Evidence and decision

161 Python tests passed on Linux with Python 3.12.16. The four methods in test_independent.py include 74 scenario checks covering the nine listed domains with volume symptoms, changed identifiers, noise and evidence removal. See blind_results.md for the 39 deferred cases. The scenarios and their expected outcomes were authored separately from the investigator within the same project. They are synthetic regression checks after fixes. They do not estimate unseen organizer accuracy.

| Suite | Adaptive | Fixed | Latest attempt |
|---|---:|---:|---:|
| Original, 50 reads |14/14|14/14|12/14|
| Frozen, 50 reads |20/21|20/21|13/21|
| Frozen, 12 reads |19/21|19/21|13/21|
| SQLite, 50 reads |8/8|8/8|8/8|
| Evidence probes, 50 reads |20/20|20/20|18/20|

The earlier 2.0 mirror and this candidate both scored 20/21 adaptive at 50 and 19/21 adaptive at 12. Fixed and adaptive consumed 218 reads each at 50 and 213 each at 12 in this candidate. No adaptive advantage established. The missed untyped healthy case remains inconclusive because the alerted dimension is unspecified. Latest-attempt returned six unsupported SQLite results despite eight correct labels. Adaptive and fixed had zero unsupported results in both strict suites.

63 packages passed consistency checks for offline views, traces, citations and proposal verification. 10 changes were proposed, 10 conditional, 4 no change and 39 requests for evidence. The release used 640 reads, zero external services and no LLM. See USAGE.md. Keep the symbolic engine as the demo default. Optional model results are separate.

The Playwright suite passed in real headless Chromium at CSS widths 1366 and 390 including reinvestigation, approval, export, rejection and reload. Python Hypothesis generated 120 additional checks over budget, scope, domain and timing. No native Windows rerun or organizer evaluation occurred. A live presentation and eligibility confirmation remain team responsibilities. FAQ Q18 and Q63 allow team-defined schemas. Q73 requires original work within the permitted period.

## External tools and scope

[Playwright](https://github.com/microsoft/playwright) drove qa_studio.cjs. Set QA_EXECUTABLE to a compatible Chromium executable if needed. [Hypothesis](https://github.com/HypothesisWorks/hypothesis) 6.179.0 ran the optional properties script. [RCAEval](https://github.com/phamquiluan/RCAEval) was reviewed for independent evaluation. Its microservice localization task needs a separate mapping for these data contracts and approval outcomes. No RCAEval scores are claimed.

## Optional model experiment

Three synthetic cases (pipeline, memory and application) were each run with symbolic planning, with a local model planner and as a model-only classification task. We repeated with JSON grammar and a stricter response schema. The model-only task saw the signal and selected input tables, with no verification tools. Only the family label was scored. Its output was invalid on all three JSON-only calls and correct on one of three schema-constrained calls.

All six assisted runs reached the eight-second call limit and reverted to symbolic planning. All six had the correct family and status, as did the paired symbolic runs. The adapter finished generation after timeout. No benefit from live model planning is established. Some runs overlapped other QA and the local server queued requests, so times cannot be compared as isolated throughput. Keep optional inference off for judging unless retested. This used actual Qwen weights through a test adapter, without testing Ollama itself.

For the original 2.1 baseline see 83c92d7. The earlier publication blocker was resolved via the owner's GitHub session. The connector alone still denied writes during the follow-up audit.
