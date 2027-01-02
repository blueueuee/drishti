# Drishti master tracker

**Current release** Level 2. See [roadmap](../../ROADMAP.md) and [verification](../../VERIFICATION.md).

**Core innovation** Evidence-bound remediation with a decision-only human gate.

**Architecture** RSEO 4, read-only adapters, optional local model and separate review journal.

## Historical planning records

## Roadmap

Dependencies below describe the planned order of work. For each task, record the evidence in its linked deliverable. Check the box and set the status to **Completed** only after verifying the completion criteria against that evidence.

- [ ] **T01 — Requirements extraction** · Under Review
  - **Dependencies** Official problem statement
  - **Completion criteria** Complete requirements and constraints matrix verified against the official problem statement.
  - **Deliverable** [01_REQUIREMENTS.md](01_REQUIREMENTS.md)
  - **Required evidence** A section reference for each matrix row and a coverage check against every section of the dated source.

- [ ] **T02 — Deep research** · Pending
  - **Dependencies** T01
  - **Completion criteria** Research papers, patents, GitHub repositories and industry solutions reviewed with verifiable sources.
  - **Deliverable** [02_RESEARCH_LOG.md](02_RESEARCH_LOG.md)
  - **Required evidence** A retrievable citation or permalink for each item, with the finding, its relevance and its limitations.

- [ ] **T03 — Prior-art comparison** · Pending
  - **Dependencies** T01, T02
  - **Completion criteria** Existing solutions systematically compared.
  - **Deliverable** [03_PRIOR_ART_MATRIX.md](03_PRIOR_ART_MATRIX.md)
  - **Required evidence** A matrix using common comparison criteria, with source links for claims and unknowns identified.

- [ ] **T04 — Research gap identification** · Pending
  - **Dependencies** T03
  - **Completion criteria** 5–10 evidence-backed technical gaps identified.
  - **Deliverable** [04_RESEARCH_GAPS.md](04_RESEARCH_GAPS.md)
  - **Required evidence** For each gap, cite the comparison rows and underlying sources that support it.

- [ ] **T05 — Innovation development** · Pending
  - **Dependencies** T04
  - **Completion criteria** Candidate solutions documented.
  - **Deliverable** [05_CANDIDATE_INNOVATIONS.md](05_CANDIDATE_INNOVATIONS.md)
  - **Required evidence** For each candidate, record the gap it addresses, its proposed mechanism and assumptions.

- [ ] **T06 — Critical evaluation** · Pending
  - **Dependencies** T01, T05
  - **Completion criteria** Novelty, feasibility, technical depth and hackathon relevance evaluated.
  - **Deliverable** [06_INNOVATION_EVALUATION.md](06_INNOVATION_EVALUATION.md)
  - **Required evidence** A comparison across all four criteria with reasons, supporting references and unresolved uncertainties.

- [ ] **T07 — Innovation selection** · Pending
  - **Dependencies** T06
  - **Completion criteria** Core innovation finalized with documented justification.
  - **Deliverable** [07_FINAL_INNOVATION.md](07_FINAL_INNOVATION.md)
  - **Required evidence** An approved decision linked to the candidate comparison, including trade-offs and reasons for the choice.

- [ ] **T08 — Algorithmic framework** · Pending
  - **Dependencies** T07
  - **Completion criteria** Mathematical formulations and algorithms defined.
  - **Deliverable** [08_ALGORITHMIC_FRAMEWORK.md](08_ALGORITHMIC_FRAMEWORK.md)
  - **Required evidence** Definitions of inputs, outputs and assumptions, with pseudocode or worked examples that can be checked.

- [ ] **T09 — System architecture** · Pending
  - **Dependencies** T01, T08
  - **Completion criteria** Complete implementation-ready architecture reviewed.
  - **Deliverable** [09_SYSTEM_ARCHITECTURE.md](09_SYSTEM_ARCHITECTURE.md)
  - **Required evidence** A dated review covering component boundaries, data flows, read-only investigation and the human approval gate.

- [ ] **T10 — Pre-development specification** · Pending
  - **Dependencies** T09
  - **Completion criteria** Interfaces, schemas, technology stack and test cases finalized.
  - **Deliverable** [10_IMPLEMENTATION_SPEC.md](10_IMPLEMENTATION_SPEC.md)
  - **Required evidence** Reviewed interface and schema definitions, a recorded stack decision and test cases linked to requirements.

- [ ] **T11 — Implementation** · Pending
  - **Dependencies** T10 and confirmed permitted implementation period
  - **Completion criteria** Working end-to-end system built within the permitted hackathon period.
  - **Deliverable** [11_DEVELOPMENT_LOG.md](11_DEVELOPMENT_LOG.md)
  - **Required evidence** Dated commits, the applicable organizer timing rules and reproducible evidence of an end-to-end run.

- [ ] **T12 — Evaluation and demonstration** · Pending
  - **Dependencies** T11
  - **Completion criteria** Benchmarks, stress tests, documentation and demo completed.
  - **Deliverable** [12_EVALUATION_REPORT.md](12_EVALUATION_REPORT.md)
  - **Required evidence** Reproducible benchmark and stress-test conditions and results, linked documentation and a demo artifact.

## T01 review status

Initial requirements extraction and the completeness audit are complete. The requirements document records the drafted acceptance criteria, open questions and discrepancies found when comparing the audit with all five pages of the official statement. [T01 requirements and source cross-check](01_REQUIREMENTS.md#17-independent-source-cross-check)

Independent verification of the committed documentation is pending. T01 remains Under Review, with 0/12 tasks verified. T02 remains Pending.

## Updating progress

Supported statuses are **Pending**, **In Progress**, **Under Review**, **Completed**, **Blocked** and **Needs Revision**. For a blocked task, link its entry in the [blocker register](BLOCKERS.md). For a task needing revision, record the evidence or criterion that needs attention.

When a status changes, update its checkbox, the active task, the date and the history below. Calculate overall completion as the number of verified, checked tasks divided by 12. If verification is withdrawn, reopen the task and recalculate.

## Progress history

| Date | Change | Verified completion |
| --- | --- | --- |
| 2026-12-18 | Initialized the roadmap under [D001](DECISION_LOG.md#d001). Opened T01 for requirements extraction. | 0/12 (0%) |
| 2026-12-18 | Set T01 to Under Review at the project owner's request. Recorded reported analytical completion and pending audit import and independent repository verification. | 0/12 (0%) |
| 2026-12-18 | Imported the supplied audit, cross-checked the five-page organizer PDF, drafted acceptance criteria and recorded Q01–Q15. Resolved the source-access blocker. Independent verification of the committed documents remains pending. | 0/12 (0%) |

## Level 1 branch update | 24 December 2026

The roadmap above records the original planning state. D006 documents the supplied implementation and authorized Level 1 changes. T08–T12 are under review for Level 1 only. See [development](11_DEVELOPMENT_LOG.md) and [evaluation](12_EVALUATION_REPORT.md). No full-roadmap completion is asserted. Official input compatibility is still open under Q02 and Q03.

## Investigation Studio | 24 December 2026

Branch `frontend/investigation-studio` adds a local web client on port 8770. The investigation engine remains unchanged. Browser checks covered the Blender lens, case switching, diagnosis citations, timeline, evidence and mobile layout. A clean extraction returned 63 reports with 631 total tool calls, respected the three-read limit for sample 12 and identified the transient breach in the recovery sequence. The Python suite passed 74 tests with one skip. These checks cover the bundled fixtures only.

Guided homepage and searchable Cases tab verified on 24 December 2026. Browser checks covered mobile, pagination, search and the worked example. The Python suite passed 74 tests with one skip.

Release checks on 24 December 2026 covered 63 HTTP investigations, offline report navigation and the revised homepage. The full suite passed 74 tests with one skip. The original report interface was replaced across the 64 stored exports.

Home page refinement | The closing human review illustration was checked at desktop and mobile widths. The API and hero model remain unchanged.

Visual QA | Aligned the three homepage headings and removed duplicate step labels. Verified equal left margins at desktop and phone widths and checked all four investigation views at phone width.

## Level 2 recheck | 28 December 2026

Rechecked the approval boundary, evidence provenance and parsing. See D011 for branch publication scope. The [engineering report](../Drishti_Round2_Engineering_Report.pdf) covers the 19 policies and the [verification log](../../VERIFICATION.md) records test boundaries. Checked sample outputs live in examples/level2. Official venue integration, live presentation and submission remain external.

## 29 December 2026 · Level 2.1 review

T11 and T12 remain under review. See [D012](DECISION_LOG.md), [implementation](../../HARDENING.md) and [checks](../../VERIFICATION.md). Pending venue schema and rehearsal with an installed model and browser. Baseline e8dfcdb remains on GitHub until the reviewed changes are applied.

## 29 December · T12 verification update

Level 2.1 was published at 83c92d7. The [follow-up audit](../../AUDIT.md) records the subsequent timing, safety, remediation and browser checks. T11 and T12 remain under review pending eligibility confirmation, target-machine rehearsal and the live evaluation. FAQ Q18 and Q63 allow our documented input and output schemas. Earlier planning checkboxes are historical.

## 29 December 2026 | GPU planning trial

Target laptop regression and Chrome rehearsal completed. See [GPU review](../../GPU_REVIEW.md). T11/T12 remain under review pending team rehearsal, eligibility and the venue contract.

## 29 December | Rehearsal candidate

T11/T12 remain under review. See [results](../../TRIAL.md) and [speaker guide](../../REHEARSAL.md). Await permitted-period confirmation, team review, independent unseen inputs, in-person rehearsal and the official adapter contract.

## 29 December | Plain-language review screens

T11/T12 remain under review. Diagnosis and supporting records use descriptive labels. The UI separates the proposal, risks, validation, alternatives, AI checks and reviewer decision. Original identifiers and full receipts remain in JSON and trace downloads. See the updated [walkthrough](../../REHEARSAL.md) and browser checks in qa_studio.cjs.

## 2 January 2027 | Local review build

T11 and T12 remain under review. The local candidate covers optional model startup, sender-declared delivery alerts and verification of proposed changes. See the [development log](11_DEVELOPMENT_LOG.md) and [evaluation report](12_EVALUATION_REPORT.md). Organizer requirements, eligibility and independent review remain open.
