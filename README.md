# Drishti | IITM FedEx SMART Center · Level 2

Team JUPYTER · Shanmukh Bollam, Pratham R, Kesav Morathoti

Drishti investigates a single delivery alert, checks competing explanations against retrieved evidence and hands an engineer a proposed response. It cannot execute a repair. The approval package records the decision and ends the workflow.

## 2 January 2027 | Local review build

Run Start_Drishti.cmd for symbolic planning. For the assisted demo, run Ollama with qwen3:4b installed and launch Start_Qwen_Demo.cmd. The server requests an empty local model load before announcing its URL. Allow up to 45 seconds. An unconfirmed load still permits bounded planning with symbolic fallback. The demo permits one selection per investigation. No approval can apply a change.

For delivery alerts, the sender should supply signal.kind as volume, freshness or volume_or_freshness. For a provider export missing kind, type and metric_id, the sender can declare the confirmed contract during import. For example, when the monitor covers both dimensions, run

    python adapters.py inbox snapshot --delivery-kind volume_or_freshness

Use a new destination. The importer records the declaration in provenance.json. Never guess the contract from counts, labels or free text. Arrival exactly at the limit meets the freshness requirement. Healthy delivery alone cannot dismiss an unspecified alert. See [verification](VERIFICATION.md) for test boundaries.

## Audited Level 2.1 candidate

See [audit results and reproduction](AUDIT.md), [input formats and planning](HARDENING.md) and [deferral review](blind_results.md). Use the bundled source or the branch containing AUDIT.md. The previously published examples/level2 directory and engineering report describe the earlier release. Regenerate with python release.py in a fresh output directory. SQLite collection requires closed standalone exports with no journal or WAL sidecars.

## Run the complete application

Extract the project to a writable folder. Use Python 3.10+ with SQLite JSON support (tested on Windows with Python 3.12.10). Double-click Start_Drishti.cmd or run this from the project root.

    python server.py --open

The server listens on http://127.0.0.1:8770/ only. Keep the terminal open. Use --port 8771 if busy. No account, installation, model or network is required. The old Netlify demo serves Level 1. This release runs locally with a persistent review journal.

1. Open Cases → The empty parcel report. Check the selected transform, count discrepancy, uniqueness rule, quarantine and consumed output. Click evidence labels to see the source and row. The default 50-read limit is a ceiling.
2. Open Remediation. Compare the minimum proposal with an unsafe shortcut, deferral and a conditional numerical projection. Expand the checks for risks, validation and rollback. The prediction assumes one valid match per key and never runs SQL.
3. Open Approval. Approve records a decision only. Reject closes the current package. Request reinvestigation records a return and creates the next version. Expand Options for another investigation for an alternate budget or a complete revised JSON/ZIP for the same alert. Changing the observation requires a fresh investigation.
4. Set Max checks to 3 and Run again. Approval is withheld. Request reinvestigation with 50 reads. Previous versions remain available in Investigate → Recent reviews. Run again starts an independent package. Use Export JSON and expand Download reports for Offline HTML and Trace.

## Investigate a fresh incident

In Investigate, download the example JSON. Import that file, a ZIP of the snapshot folder, or named tables together. Use valid UTF-8 and the contract below. Only normalized evidence and bounded context leads persist. For CLI snapshots use:

    python server.py --snapshot path/to/snapshot --open
    python release.py --snapshot path/to/snapshot --out new-review

Use a fresh output path outside evidence. To create all bundled approvals and traces run the following once, or choose another new folder with --out.

    python release.py

See [examples/level2](examples/level2) for the 63 verified packages. The generator defaults to a new round2-reports folder. For another run use --out new-reports. Each output folder contains approval.json, review.html and trace.json. Totals live in usage.json. The legacy python drishti.py CLI and GET /api/report return diagnosis only.

### Input boundaries

- Combined JSON uses source names without extensions. Named CSV files use table names, headers below, JSON numbers and true/false flags. Named NDJSON or JSONL tables use one object per line. signal.json is a single object. Use edges.json containing [] for a verified isolated asset.
- Only complete key=value records in service.log qualify as telemetry. One line might contain asset=api partition=p1 run=r1 time=2026-12-21T08:11:00Z http_status=429. Supply each table only once. Complete structured records can populate profiles, changes or logs. Other log, SQL, ticket text and configuration patterns only create leads. No user query is executed. Provider exports still need explicit bindings per adapters.py. Names in contextual files must be pseudonymous.
- A new quality dimension can use profiles.quality_value, changes.quality_limit and an effect with field quality_value for the same run. Supply one dimension per run. Paired unfamiliar fields such as skew_actual and skew_limit produce leads only. Add a verified mechanism by extending FIELDS and RULES, mapping its domain and adding a PLAYBOOK entry plus positive, contradictory, missing and renamed tests.
- Up to 32 selected files, 2 MB per expanded file, 6 MB total, 48 entries per ZIP and 5,000 records per table. Avoid duplicate keys, links, nested archives and extra metadata. Supply short pseudonyms. Free-text fields are discarded. Identifier filters reject common token and contact patterns but cannot recognize arbitrary real names. Do not import unredacted personal or confidential material.
- The default journal reviews-v21.sqlite stores normalized snapshots, package evidence and reviewer decisions locally across restarts. Use --journal path/to/private.sqlite to isolate a session. Keep journals outside evidence, restrict local access and remove the private journal after the session when records are no longer needed. Never distribute a journal. Reviewer A/B/C are demo aliases, without authenticated identities. The app is for one trusted local operator. Do not expose the port publicly.

### Live read-only SQLite source

Run a separate producer in a second terminal in this folder. It creates synthetic data, executes actual SQLite operations and appends telemetry to demo.sqlite. Run once per scenario or use --every 30 for repeated batches.

    python producer.py fanout --rows 92
    python producer.py healthy --rows 92

Use Investigate → Capture latest batch after each command. It reads the latest committed batch on demand, without modifying the database. Each batch has its own IDs. Times use a simulated timeline relative to capture. To connect a compatible existing SQLite telemetry database, start the server with --telemetry path/to/source.sqlite. The required table is telemetry(id INTEGER PRIMARY KEY, payload TEXT), one combined JSON snapshot per row. No arbitrary database discovery, public upload service or automatic cloud connection is assumed.

### Model and limits

RSEO 4.0 ranks reads and verifies numeric predicates, producer selection, observed symptoms and timing. The default is deterministic. Optionally pass --model INSTALLED_TAG with a running loopback Ollama server. It receives only field names, rule labels, symptom classes and category indexes. It can prioritize scoped evidence reads and competing explanations during investigation. It has no authority to introduce a cause, approve or act. Without the optional model, symbolic checks continue. See USAGE.md for measurement boundaries.

The system addresses row volume, freshness and explicitly contracted numeric alerts. A process reporting success can be the origin when measured effects and lineage support it. A wrong value with a normal row count and no typed quality signal may remain undetected. A duplicate mapping or a particular source edit cannot be inferred solely from output counts. Git inspection is limited to explicitly configured local commits. Provider data needs scoped exports. Official venue formats were unavailable.

## Verification

    python -m unittest -v
    python audit_eval.py
    python benchmark.py

Optional UI regression with Node, Playwright and installed Chrome on Windows uses node qa_studio.cjs. It launches a disposable server and browser profile. See VERIFICATION.md, ROADMAP.md, DEMO.md and Drishti_Design.pdf. Original Level 1 reports and instructions are historical.



## Snapshot contract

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


See docs/drishti/LEVEL1_README.md for archived commands.

## 29 December 2026 | GPU planning trial

For the optional local Qwen3 4B planner, see [Windows setup, benchmark results and demo checks](GPU_REVIEW.md). Symbolic planning remains the default.

## Windows rehearsal candidate

Start with [REHEARSAL.md](REHEARSAL.md). Double-click Start_Qwen_Demo.cmd to generate a separate demo batch and launch the website on port 8771 with a one-call cap. See [measured tradeoffs](TRIAL.md). The original launchers remain symbolic. The current design and slides are Round2_Design.pdf and Round2_Presentation.pdf.
