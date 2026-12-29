# Drishti blocker register

## Open questions from the T01 audit

The following questions are open pending organizer clarification. The status reflects the five-page statement supplied for T01. Resolution evidence is pending for each entry. See [the requirements audit](01_REQUIREMENTS.md#14-open-questions).

| ID | Question | Affected tasks | Status | Resolution approach |
|---|---|---|---|---|
| Q01 | Permitted pre-hackathon preparation | T02–T11 | Open question | Confirm permitted preparation with organizers before undertaking work of uncertain eligibility |
| Q02 | Official incident bundle format | T09–T12 | Open question | Obtain official sample/specification |
| Q03 | Available tool endpoints | T09–T12 | Open question | Obtain endpoint documentation |
| Q04 | Supported platform technologies | T09–T12 | Open question | Confirm organizer environment |
| Q05 | Available lineage/dependency information | T08–T12 | Open question | Inspect official bundle/spec |
| Q06 | Historical incident availability | T08–T12 | Open question | Confirm available sources |
| Q07 | Multiple root causes permitted | T08–T12 | Open question | Clarify incident and scoring model |
| Q08 | RCA scoring methodology | T06–T12 | Open question | Obtain rubric |
| Q09 | Required JSON schema | T10 | Open question | Obtain output contract |
| Q10 | Permitted external model APIs | T09–T11 | Open question | Confirm organizer policy |
| Q11 | Approved data-processing environment | T09–T11 | Open question | Confirm security and egress policy |
| Q12 | Final resource limits | T10–T12 | Open question | Obtain evaluation limits |
| Q13 | Practice incident number and availability | T10–T12 | Open question | Obtain practice materials |
| Q14 | Reinvestigation evaluation | T09–T12 | Open question | Confirm review lifecycle |
| Q15 | Final dates | T11–T12 | Open question | Monitor official announcements |

## Open questions from project initialization

Each entry below requests organizer information. Severity is unassessed until the team establishes an impact on a specific task. Mark a task Blocked only when a confirmed dependency prevents it from proceeding.

| Blocker ID | Description | Severity | Affected tasks | Status | Dependencies | Resolution plan | Resolution evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Q001 | What preparation is permitted before the hackathon? | Unassessed | T01–T11 | Open question | Official preparation and original-work rules | Check the published rules and seek organizer clarification for ambiguous activities. | Pending — cite the applicable rule or dated clarification. |
| Q002 | Will official incident bundles be available, and when? | Unassessed | T01, T10–T12 | Open question | Organizer release or access instructions | Check the official materials for availability, access conditions and timing. | Pending — cite the release notice or organizer statement on availability. |
| Q003 | What evaluation environment and tool endpoint specifications apply? | Unassessed | T01, T09–T12 | Open question | Official environment and endpoint documentation | Obtain the specifications and trace applicable constraints to the requirements matrix. | Pending — cite the versioned specification or dated organizer response. |
| Q004 | What are the final evaluation dates and resource constraints? | Unassessed | T01, T06, T10–T12 | Open question | Official schedule and resource limits | Confirm the evaluation window and limits against the organizer's latest instructions. | Pending — cite the dated schedule and documented limits. |

Initialization questions remain open. Track shared answers together. Q001 relates to Q01. Q002 relates to Q02 and Q13. Q003 relates to Q03, Q04 and Q11. Q004 relates to Q12 and Q15.

## Confirmed blockers

When an answer confirms a blocker, link its question ID and record the same fields above, including the specific work prevented, severity and resolution plan. On resolution, link the evidence and update each affected task in the [master tracker](00_MASTER_TRACKER.md).

None active.

## Resolved blockers

### B001

| Field | Record |
| --- | --- |
| Blocker ID | B001 |
| Description | The conversation read tool truncates the T01 independent requirements audit at 20,000 characters, midway through hidden complexity analysis. The complete Q01–Q15, research priority map, traceability framework and completion checklist are unavailable in the retrieved text. The official problem statement itself is also required to verify the audit's source references. |
| Severity | Blocks complete audit import and source verification for T01. |
| Affected tasks | T01 |
| Status | Resolved — 2026-12-18 |
| Dependencies | Complete audit text or export, and the official problem statement or an accessible source URL. |
| Resolution plan | Obtain the complete audit from the project owner, import its requirements and questions, and verify citations against the official statement. |
| Resolution evidence | The project owner supplied the complete Markdown export and official PDF. Their provenance and the review of all five pages are recorded in [T01 requirements](01_REQUIREMENTS.md#17-independent-source-cross-check). |

The original truncated audit was assistant message 0dbb7d5d-5064-42e7-b830-e3f147167ad4. [Source conversation](https://chatgpt.com/c/6b2426b5-bc6c-83ee-aed3-72ba06b3f1f8)

## Level 2 | 27 December 2026

Official bundle and endpoint formats remain unavailable. No local model service was installed for a live inference check. Edge failed to launch in the test environment. Disposable Chrome passed at both widths. No public deployment was made.

## 29 December 2026

GitHub refused tree creation (HTTP 403). A patch against e8dfcdb is supplied separately. Browser launch was unavailable in the Linux build environment. Local model quality, production data and the venue schema remain unverified.

Windows Chrome and local inference have now been exercised. Unresolved items are organizer eligibility, input schema, official live evaluation and team rehearsal. The release candidate is local pending review.
