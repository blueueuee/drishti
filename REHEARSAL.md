# Drishti | Round 2 rehearsal candidate

Team JUPYTER | 29 December 2026 | Local Windows build based on 53a1190

## Start here

Extract the entire ZIP to a writable folder. With Python 3.12, Ollama running and qwen3:4b already pulled, double-click Start_Qwen_Demo.cmd. Leave the terminal open. Go to http://127.0.0.1:8771/#investigate. Each launch appends a synthetic batch to rehearsal-demo.sqlite. Decisions stay in rehearsal-reviews.sqlite. Keep those files private. Stop with Ctrl+C before relaunching.

For the offline symbolic demo use Start_Live_Demo.cmd on port 8770. This uses its own demo database. The old public page is a separate build. Never expose Ollama to the internet.

## Three-minute walkthrough

| Time | Screen and action | What to explain |
| --- | --- | --- |
| 0:00 | Investigate, Max checks 50, Capture latest batch | A local producer generated this fresh synthetic batch. The investigator only reads it. |
| 0:20 | Evidence and timeline | Find 92 input rows and 115 joined rows. The extra 23 rows caused quarantine. Follow the transform and lookup evidence to the report. Use the actual citation links on screen. |
| 0:50 | Approval, How Drishti checked this | Show calls, accepted choices and the selected source. A model proposes a check. The verifier can discard the hypothesis. A zero-call or fallback run must be disclosed. |
| 1:10 | Remediation, expand the proposed plan | Restore one valid match per key. Dropping genuine matches risks undercounting. Compare key multiplicities, values, row totals and quarantine status. Roll back to a verified revision and retain quarantined inputs if validation fails. |
| 1:40 | Set Max checks to 3 and Run again, then Approval | Insufficient reads should withhold approval. Point out what is missing. Request reinvestigation at 50. |
| 2:05 | Approve the revised review, reload, use Export JSON and Download reports for Offline HTML and Trace | The journal records the decision. Show applied=false. No change is executed. |
| 2:35 | Investigate files with examples/drift_index-late.json | The control arrived after the observation. Show the missing evidence and absence of a plan. Compare drift_index-breach.json if time permits. |
| 2:55 | Close | From a single signal to a cited recommendation, an engineer keeps control. |

For a rejection, upload examples/latency.json and reject the new review. For a false alarm, run the following in a second terminal in this directory, then capture latest batch again.

    python producer.py healthy --rows 92 --db rehearsal-demo.sqlite

## Questions from judges

- **Why use Qwen?** It can select a different evidence source from an allowed menu. In the 25-case one-call trial it changed two choices. It did not improve final accuracy. Symbolic mode is faster.
- **Can it invent causes?** A model choice is only a lead. Inspect verification, execution scope, time ordering and retrieved references. Unknown causes may be deferred. The model never receives arbitrary tool access.
- **Why 20/21?** The frozen healthy case omits the alert kind. Delivery is on time, but the incoming alert could concern a different metric. Ask the sender for the monitored dimension. A separate copy typed as volume_or_freshness clears. The original score stands.
- **What is live?** The local producer, investigator, model, decisions and exports run live on synthetic data. External integration requires the actual source contract and read-only access.
- **What if Ollama fails?** Explain the fallback shown in the report. Use the symbolic launcher if necessary. Never claim model use from a diagnosis alone.

## Before submission

1. Confirm the permitted work period, team eligibility and venue contract with organizers. Keep the current branch separate until review.
2. Have a teammate supply an unseen masked case with a sealed expected answer. Record expected class, missing evidence, actual citations and approval state. Compare fixed and adaptive at the same budget. Never tune directly to a hidden label.
3. Rehearse with speakers and the actual projector. Check browser zoom, power, offline fallback and exported files. Run official inputs only after validating the adapter.
4. Read Round2_Design.pdf, Round2_Presentation.pdf, USAGE.md and the regenerated approval bundles. Regenerate after integration. Exclude local journals and credentials.
