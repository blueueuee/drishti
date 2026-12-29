# Round 2 local verification | 29 December 2026

This candidate builds on 53a1190. Keep symbolic mode as default. Use Start_Qwen_Demo.cmd to show an optional local evidence choice. One call saves time relative to two on these fixtures. It still costs more than symbolic mode. The two-call configuration remains available with python server.py --model qwen3:4b --model-calls 2.

## Fresh probes

Thirteen synthetic cases authored for this revision test queue delays, a decoy execution, wrong execution, missing control, missing or unrelated effect, late control, healthy thresholds and explicit versus omitted alert kinds. The expected outcomes are two diagnoses, six deferrals and five clearances. All 13 matched fixed and adaptive planning and both Qwen caps at 50 reads. These are developer probes with known expectations. Independent team or organizer validation remains outstanding.

| Cap | Median ms on the seven cases requiring investigation | Accepted model choices | Reads across 13 |
| --- | ---: | ---: | ---: |
| Symbolic | 19 | 0 | 92 |
| One | 371 | 7 | 92 |
| Two | 723.9 | 14 | 92 |

One pass, alternating cap order. Includes a slow first two-call run. This is descriptive timing on one laptop. No model fallback occurred in these trials. See verification/rehearsal_caps.jsonl. Run python trial_caps.py for the typed comparison and paired rows. Run python rehearsal_eval.py for fixed and adaptive.

## Earlier comparison, rerun with one call

Run python gpu_eval.py --model qwen3:4b --model-calls 1 --budget 50. See verification/one_call.jsonl. All modes matched 25/25. Median elapsed time was 23 ms fixed, 12.2 adaptive and 350.6 assisted. Each used 223 reads. Two drift cases changed the source order. Twenty-one calls succeeded. No advantage in end accuracy. The synthetic fanout example in verification/qwen_example shows why verification matters. The model picked logs and F1b, while the supported diagnosis was F3.

## The frozen discrepancy

The unchanged challenge score remains 20/21. The original healthy-on-sla reports 724 of 724 records and arrival at five minutes with five allowed. It never specifies which kind of alert fired. In a separate in-memory copy adding only signal.kind=volume_or_freshness produces false alarm. Keep the sender contract explicit. Never infer that all alerts with healthy delivery counts are false.

## Regression and handoff

Python ran 166 tests including one skip. 120 generated checks passed. All 63 packages passed reference, trace and offline consistency checks and rendered in both review views. Chrome at 1366 and 390 passed in symbolic and one-call modes, including fresh batch, reinvestigation, approval, rejection, downloads, reload and two uploaded drift variants. Set QA_MODEL=qwen3:4b and QA_CAP=1 for the assisted run of node qa_studio.cjs. See GPU_REVIEW.md for dependencies.

The ZIP contains a fresh approvals directory. Use that directory instead of archived examples. The separate verification/qwen_example uses the default pipeline fixture, distinct from the 92-row live demo. The live trial requires an organizer schema, authorization and an in-person rehearsal. No merge or deployment is implied.
