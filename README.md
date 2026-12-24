# Drishti | SHAASTRA 2027 • Level 1

A late parcel report has two upstream failures. Which attempt explains the missing rows? Drishti checks the delivery contract, follows dependencies, and tests each candidate against the selected execution and observed impact. A missing manifest can leave a real incident unresolved.

## Run in one command

Run `python server.py --open` in this folder or double-click **Start_Drishti.cmd** on Windows. The local dashboard and Python backend share http://127.0.0.1:8765/. No separate frontend build is required. Use Python 3.10+ and stop with Ctrl+C.

Choose an incident and click **Investigate**. The server reads the snapshot again on every request. The JSON link repeats the same investigation, so resource measurements may vary.

| Demonstration | What to check |
|---|---|
| sqlite/fanout | A SQLite join over 60 synthetic rows produces 75. Quarantine leaves zero published rows. |
| 11 and 12 | Changing only the manifest changes which attempt the evidence supports. Both investigate missing rows. Neither establishes the cause of the delay. |
| probes/late-full-transfer | All 72 rows arrived, but the transfer missed its due time by 15 minutes. |
| probes/effect-after-consumption | The recorded effect is too late to explain the report. |
| Recovery demo | One duplicate and a healthy observation ten minutes later. |

Use `python server.py --snapshot path/to/snapshot` for a trusted, pre-sanitized external export. Publish complete snapshots between requests. The command selects the folder at startup. The browser cannot supply arbitrary filesystem paths. Use only on a trusted machine. For live judging, the simulator runs actual SQL via `python demo.py --sqlite --console`. A direct feed to an organizer platform requires its endpoint and schema.

[Level 1 presentation](Drishti_Level1_Presentation.pdf) · [Technical design](Drishti_Technical_Design.pdf) · [Usage](USAGE.md)

## Export a standalone report

Extract the archive, open a terminal in the Drishti directory beside this file and run

    python drishti.py

Use python3 on Unix or py -3 on Windows if needed. Python 3.10+ with its standard library is sufficient. No installation, environment variables, cloud accounts, credentials, downloads, model weights or network are needed. Use a writable working directory and a modern browser to open results/index.html. The same report is in results/diagnosis.json. Reusing an output directory replaces those reports. Invalid inputs or unsafe paths produce a nonzero exit. Inconclusive investigations still produce valid reports.

## Executable validation

    python demo.py --sqlite --console
    python demo.py --sqlite
    python audit_eval.py --json
    python alerts.py sample_extensions/sqlite/fanout sample_extensions/sqlite/fanout sample_extensions/sqlite/recovered

SQLite runs actual joins, profile queries, quarantine and publication against synthetic parcel data. Times use a repeatable logical clock. Only telemetry goes into the investigation directory. The scenario selector and expected mechanism stay in the harness. The demo creates temporary files. Without --console the dashboard opens locally for each execution.

The audit compares the same snapshots at equal read limits. Exact matches require the correct status and set of rule, asset and run triples. Unsupported claims also include missing evidence references. Inspect the two metrics together. The frozen benchmark retains an untyped healthy alert which formerly counted as a false alarm. The stricter clearance policy abstains on that input. The regression test separately exercises a typed copy.

Batch correlation requires stable identifiers within one environment. It groups identical supported cause sets, records duplicate notifications and distinguishes later recovery from an originally healthy observation. The recovery interval is a gap between observations. Use --recovery-minutes to set the transient window.

## Development checks

Run python demo.py for a temporary four-step interactive session. Use python demo.py --console to skip browser launch. Only a disposable copy of the simulated manifest changes. The input interpreter has no write tools. Use python benchmark.py to compare adaptive scheduling, fixed source order, latest completion, lone-attempt trust and eager collection. The challenge generator is separate from the simulator and locked by a content digest. It is a synthetic regression suite after first use. It cannot estimate production accuracy.

For provider exports run python adapters.py inbox snapshot and inspect the sidecar provenance.json. The module docstring and test_adapters.py show the required bindings for Airflow task instances, dbt run results and Google Cloud log records. These are offline subsets with trusted asset mappings, transfer impact and policy inputs.

## Live demonstration

    python drishti.py samples/11 --out demo11
    python drishti.py samples/12 --out demo12
    python drishti.py samples/13 --out demo13
    python drishti.py samples/12 --budget 3 --out limited
    python -m unittest -v
    python evaluate.py

1. Open demo11/index.html. The report missed a 10-minute limit by 10 minutes and delivered zero of 100 rows. Two failed transform attempts are plausible. Expand Hypotheses and follow the evidence links. Neither attempt can be attributed without a selection record.
2. Compare samples/11 and samples/12. Only manifests.json changes. The selection points to t1. Its join produced 135 rows from 100 under a uniqueness requirement. The later null breach belongs to t2. Inspect Updates for the exclusion and Trace for the reads.
3. Case 13 preserves two causes on separate paths. The three-read run confirms the symptom but lacks enough evidence for attribution. Case 10 is a false alarm. Case 14 contains an unfamiliar failure. Cases 01–09 each exercise one mechanism in the design document.
4. For a fresh challenge, copy case 12 to a new folder and change the transform manifest run from t1 to t2. Leave the observations untouched. Re-run with that folder. The selected cause becomes the null-count breach. This modification is a test on a copy only.

Run python refresh.py from the project root to rebuild the synthetic inputs, reports, budget comparisons and test transcripts. This overwrites bundled examples. Keep external data outside the fixture folders. Running evaluate.py creates 14 report pairs and measurements.json on demand. simulate.py separately recreates the sample files and overwrites those examples. Neither simulator nor expected.json is used by the agent.

## Input contract

    python drishti.py path/to/snapshot --out new-report --budget 50

One folder represents a single investigation. The read budget is 3–100. Use UTF-8 JSON and UTC timestamps in YYYY-MM-DDTHH:MM:SSZ. Supply short pseudonymous identifiers made of letters, digits, dots, underscores, colons, plus signs or hyphens. One asset and partition should have one authoritative metric at the observation cutoff. Supply complete run history. Each source except signal is an array of objects. See samples/12 for a complete example.

| File | Required contents |
|---|---|
| signal.json | Object with asset, partition, kind (volume, freshness or volume_or_freshness), optional alerts array of related IDs and optional text. Free text is withheld. Duplicate IDs count once within this group. |
| metrics.json | asset, partition, time, actual and expected row counts, sla_minutes, delay_minutes, critical boolean |
| edges.json | src, dst, src_run, dst_run, consumed_at, input_rows and expected_rows. For timing evidence, add due_at in UTC to each measured transfer. A shortfall supports volume propagation. Freshness requires a recorded late transfer with enough delay to explain the breach. Legacy snapshots may instead use src, dst and affected throughout. |
| runs.json | asset, partition, run, time of completion, status (ok or failed), version |
| manifests.json | asset, partition, run, time of selection. Required even for one observed attempt on an active path. |
| logs.json, profiles.json, changes.json | asset, partition, run, time, field and numeric value. Use the field names in drishti.py FIELDS. Use consistent units for each comparison, seconds for timeout, MiB for memory, 0/1 for flags. |
| effects.json | asset, partition, run, time, event (quarantine, blocked, rejected or delay), measured field, lost_rows and delay_minutes. |
| code.json | Optional asset, partition, run, time, version and revision from a source export |
| history.json | Optional asset, time and code. Historical similarity never establishes a cause. |

Use empty arrays for sources with no records. Missing queried core files reduce confidence. Preprocess raw tickets and provider logs into this schema. Remove sensitive identifiers before import. Use read-only mounted inputs and a separate trusted output directory. The CLI has no operational write tool. The simulator and evaluation harness are for trusted local development only.

Use signal.require_effects=true to require observed consequences even when a source file is missing. Measured edges and the presence of effects.json also enable this check. This mode investigates failed executions as origin candidates and uses successful runs for propagation only. Silent defects in successful runs can remain unresolved. Legacy snapshots without effects can support a conditional volume explanation from a failed run and matching deficits. They cannot establish timing attribution from proximity alone. Alert types outside the supported set are unresolved. Untyped snapshots may still reveal a contract breach, but healthy metrics cannot dismiss the alert.

## Output and interpretation

incident_id combines target, partition and observation time. incident is true, false or null when detection is uncertain. signal and detection show the trigger and measured contract. status is diagnosed, partial, inconclusive or false alarm. classification and classes describe supported mechanisms. severity, impact, first_observed, impact_evidence, downstream and dependencies separate measured breaches from reachable assets. first_observed is the earliest recorded breach, which may differ from the origin.

causes and summary condense hypotheses. Each hypothesis includes its verdict and refs. Follow each E-number to evidence, then the named JSON source and one-based row. updates records candidate opening and attempt exclusion. trace lists read reasons, filters, results and returned references. timeline orders timed records. confidence, rationale and missing qualify the conclusion. usage measures the investigation. No repair, approval or execution occurs in Level 1.

## Scope and evaluation

The symbolic agent supports 18 mechanisms across nine families. It requires an unambiguous manifest for each contributing execution. It searches the graph after excluding inconsistent, unobserved and time-incompatible transfers, and retains one verified witness path per contributing asset. Legacy links provide only an upper bound on consumption. Measured links carry the actual input observation. Free text is excluded from operational decisions.

The planner checks identity first. Each scoped observation competes on distinguishable binary verdict pairs per configured cost, then missing checks per cost. Unknown bindings receive no separation credit. Stable ties prefer verified attempts and failures. Trace entries expose candidate scores. Costs are heuristic units, not measured latency. Read counts cover uncached requests. Optional revision checks and unresolved history reads follow evidence collection. Search stops at 12 assets, 12 attempts per asset, the configured read budget or a 60-second check before new reads. The policy does not claim exhaustive causal inference or optimality.

The 63 example investigations under generated/ include 14 original cases, eight SQLite runs, 20 strict probes and 21 frozen challenges. The adapters expect normalized snapshots and explicit provider bindings. A human reviews the evidence. Level 2 recommendations and approval decisions are outside this Level 1 build.
