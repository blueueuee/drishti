# Drishti Level 2.1 · 29 December 2026

Based on blueueuee/drishti main e8dfcdb. The prior engineering report describes 2.0. This release extends the local decision-only workflow. Keep existing journals private. Start in a new directory using Python 3.10+ with SQLite. No third-party Python packages.

    python server.py --open

## Rehearse

In another terminal run `python producer.py fanout --rows 92`. In Investigate choose Capture latest batch. Check 92 input rows, 115 join rows and quarantine. Compare ranked responses, inspect each citation and the conditional one-match-per-key projection. In Approval rerun with three reads. Confirm approval is withheld. Request reinvestigation with 50 reads. Inspect both versions. Approve the revised package and check applied remains false. Capture another batch and reject it. Run `python producer.py healthy --rows 92` then capture again. Expect a healthy clearance. Batch labels can appear as aliases. No action ever runs.

## New metrics

Upload the combined JSON in examples/latency.json. In metrics, observed and limit are finite numeric values in the same unit and window. Comparison max permits equality or less, min permits equality or more, equal requires an exact match. A single identifier binds signal, measurement and effect. Use latency, performance, error_rate, saturation, quality, distribution or metric. An unfamiliar kind with an explicit metric_id uses the generic metric contract. See metric_contract.py for the allowed units. Use fraction for 0–1 rates and percent for 0–100. Supply a precomputed distribution score or invalid-value count. No distribution or service-level objective is inferred from raw customer data.

A breach opens investigation even with healthy row counts. A supported numeric cause requires a measured predicate, selected execution, matching metric effect, field, value, units and chronology on the target. Cross-component propagation currently requires separate delivery evidence. Numeric alerts never borrow the volume path. Missing attribution withholds the change. Case identity, contract, time and observations are checked on revised evidence.

Add a reviewed rule at startup with mechanisms.register. Supply a unique family suffix, domain, label, measurement, gt or eq, named threshold and six playbook fields in order (action, prerequisite, risk, validation, rollback, rejected shortcut). Use a source of profiles or logs. No code supplied by an incident is loaded. See test_workflow.py for the extension and a full multi-source test.

## Read-only collection

    python server.py --sources private/sources.json --journal reviews-v21.sqlite --open

Keep the journal outside the private directory. Capture latest batch refreshes all configured inputs on demand. Only the operator configures filesystem paths. The following manifest adds scoped telemetry to the named JSON tables in private/base. Keep base tables and exports consistent for the duration of capture. Supply each authoritative record once.

    {
      "snapshot": "base",
      "bindings": [
        {"source":"logs","path":"app.log"},
        {"source":"config","path":"policy.ini"}
      ]
    }

A complete log record can be `asset=gateway partition=p18 run=task76 time=2026-11-20T10:17:20Z duration=3.2`. Use a separate config record with timeout=2 and its effective time. See test_workflow.py for all five source types together.

- logs and pipeline accept fully structured key=value observations. config accepts named change fields. Diagnostics use typed records only.
- sql_history binds one query_id to asset, partition, run and version. The local SQLite table query_history has query_id, finished_at (UTC), status (ok/failed) and duration_seconds. Only the fixed metadata query runs.
- monitoring matches a unique scalar Google Cloud Monitoring timeSeries export by metric_type, labels, resource and point end time. Set time, asset, partition, metric_id, unit, critical, limit and comparison. The operator supplies the measurement contract. No cloud credentials are used.
- git uses a trusted local checkout, full commit, optional previous commit, file, repository_id, asset, partition, run, version and time. Supply the deployment binding. Only the pinned blob is read and compared. A change or SQL structure is context only. Match the masked file to the private binding number. Git must be installed for this collector.
- provider_exports=true enables the existing Airflow, dbt and Cloud Logging mappings in adapters.py on the base folder. Collectors run before investigation. Binding indexes and observed records appear in evidence. Separate files have no shared transaction. Use frozen exports for consistent review.

## Privacy, planning and review

Names, revisions and arbitrary identifier strings are pseudonymized before correlation. A controlled vocabulary and short machine IDs remain readable. Set DRISHTI_ALIAS_KEY to a private random value and keep it stable. Default aliases are linkable and guessable. Supply operational numbers only. Masking cannot guarantee anonymity. Earlier journals are isolated and require private retention or disposal by their owner. Local receipts detect changed review bodies but cannot authenticate a database owner. Review aliases are for a single trusted operator.

Optional --model TAG requires an installed local Ollama model. The engine chooses execution scope. At most two calls within a shared 12-second allowance can prioritize available tests and propose hypotheses. A failed call falls back to symbolic investigation. Findings require deterministic evidence checks. Unverified questions, prompt receipts, selected sources and usage are exported. No model can supply commands, decide approval or execute repairs.

Plans include ranked strategies, a conditional projection or contract gap when justified, preconditions and measured versus possible reach. Ranking considers evidence, criticality and consumer exposure. No observed recovery or optimal repair is implied.

## Verification

    python -m unittest -q
    python audit_eval.py
    python benchmark.py
    python release.py --out review-run

The archive includes fresh per-incident JSON, HTML, trace and usage under checked-reports. The original examples/level2 on GitHub are historical. Compare frozen scores with the same alias key because ordering can change ties. There are 10 proposed changes, 10 conditional proposals, 4 no-change decisions and 39 requests for evidence. A package is an investigation record, not evidence that the incident was repaired.

Synthetic and local checks cannot establish production accuracy, business correctness of every proposal or compatibility with unseen organizer formats. Model tests use mocked responses. Run node qa_studio.cjs on a machine with Playwright and Chrome for browser verification.
