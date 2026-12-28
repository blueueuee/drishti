# Live demonstration | Team JUPYTER

Allow about four minutes. Run locally. Have the approval JSON, HTML, trace and the offline briefing available in case the display or network fails. Use pseudonymous test evidence only.

## Before the session

Start python server.py --open from the extracted project. Open a second terminal in the same directory for the independent test producer. Keep the console visible. The generator writes only its own demonstration database. Drishti reads one frozen batch. Do not use the public Level 1 site for these steps.

## 0:00–0:45 | Create a fresh alert

Run python producer.py fanout --rows 92. Select Investigate and Capture latest batch. Say “This generator just processed a fresh synthetic batch using real SQLite queries. Drishti receives the observations and the delivery signal. It never sees the scenario selector.” Identify the new partition on screen. The 92-row report is empty.

## 0:45–1:30 | Show the evidence boundary

Set the read budget to 3 and choose Run again. Show the low-confidence finding. The missing rows establish a symptom. We still need the run selection and a measured consequence. Open Approval. Approval is unavailable. Select Increase budget, expand Reinvestigation settings, use 50 and Request reinvestigation. The new package keeps a link to the earlier decision.

## 1:30–2:10 | Prove the cause

Open Diagnosis and the supporting records. Search Evidence for join_rows and input_rows. This batch has 92 input records and 115 joined rows. Uniqueness was required. Quarantine stopped publication. Follow the selected producer and downstream transfer. Open Timeline and point to the order. Use the live citation labels, which can change between runs.

## 2:10–3:00 | Evaluate the recommendation

Open Remediation. One valid match per unique input key would reduce the intermediate output by 23 rows. This projection assumes the business key and approved lookup policy are known. It cannot prove the report would recover. Show why arbitrary deduplication can destroy legitimate matches. Check the risks, impacted path, key reconciliation and rollback. An engineer must verify the mapping and previous revision.

## 3:00–3:35 | Stop at approval

Open Approval, choose a reviewer alias and record approval. Show APPROVED and No change applied. Export JSON, offline HTML and trace. The application has no execution path. Capture the same source again before the producer changes it. The original incident is still there. Reject that independent review to demonstrate the other terminal outcome.

## 3:35–4:00 | Clear a healthy alert

Run python producer.py healthy --rows 92 in the producer terminal. Capture again. Show the new batch ID, healthy delivery and No change disposition. This is a separate synthetic run, never a repair executed by Drishti.

## Backup

Open Briefing.html in a browser. Use arrow keys to move through the summary. For an offline evidence drill-down, open examples/level2/sqlite/fanout/review.html. This bundled example has 60, 75 and 0 rows. Do not mix its numbers with the live 92-row example.
