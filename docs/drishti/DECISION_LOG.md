# Drishti decision log

Give each decision a stable ID and use the fields below for subsequent entries. Link superseding decisions so the original rationale stays available.

D001–D005 record team governance and documentation decisions. The official problem statement governs requirements and competition rules.

## D001

| Field | Record |
| --- | --- |
| Decision ID | D001 |
| Date | 2026-12-18 |
| Status | Approved |
| Context | ChatGPT, Codex, Antigravity and human developers need to resume work from the same project record. |
| Alternatives considered | The initialization brief specifies the record and roadmap directly. No separate alternatives review was recorded. |
| Selected decision | GitHub is the authoritative project record. The 12-step roadmap is the approved project management framework. |
| Justification | A versioned record lets contributors find the current task, see what changed and check the evidence behind completion. |
| Supporting evidence | The project owner's Drishti initialization brief, especially Steps 2 and 4, explicitly directs this decision. The [master tracker](00_MASTER_TRACKER.md) records the approved stages. |
| Trade-offs | Contributors must transfer relevant findings and approvals from working sessions into the repository. |
| Risks | Unrecorded decisions or stale task status could mislead the next contributor. |
| Affected tasks | T01–T12 |
| Conditions for reconsideration | Revisit if organizer rules conflict with the workflow or the team approves a change to the shared record or roadmap. |

## D002

| Field | Record |
| --- | --- |
| Decision ID | D002 |
| Date | 2026-12-18 |
| Status | Approved by the project owner |
| Context | T01 defines required behavior and acceptance criteria before design selection. |
| Alternatives considered | No separate alternatives review was supplied. |
| Selected decision | Conduct technology-independent requirements analysis. |
| Justification | Requirements must remain traceable to the problem statement while allowing later evaluation of implementation choices. |
| Supporting evidence | Project owner's T01 Requirements Extraction Documentation request, Section 4. |
| Trade-offs | Concrete implementation choices require subsequent research and design work. |
| Risks | Examples in the audit could be mistaken for approved implementation choices. |
| Affected tasks | T01–T10 |
| Conditions for reconsideration | Reassess specific constraints if verified organizer requirements prescribe a technology. |

## D003

| Field | Record |
| --- | --- |
| Decision ID | D003 |
| Date | 2026-12-18 |
| Status | Approved by the project owner |
| Context | Requirements need stable identifiers for review and later traceability. |
| Alternatives considered | No separate alternatives review was supplied. |
| Selected decision | Use FR for functional requirements, NFR for non-functional requirements, SR for security requirements, DR for deliverables and CR for competition rules. Retain FC identifiers for failure-class coverage. |
| Justification | Stable categories connect requirements to acceptance criteria, design and verification evidence. |
| Supporting evidence | Project owner's T01 request, Sections 2 and 4, and the supplied audit's [classification tables](01_REQUIREMENTS.md#3-classification). |
| Trade-offs | Identifier consistency and cross-references require maintenance. |
| Risks | Renumbering or dropping an identifier can break traceability. |
| Affected tasks | T01–T12 |
| Conditions for reconsideration | Revisit a category if a verified requirement cannot be represented, preserving the mapping from existing IDs. |

## D004

| Field | Record |
| --- | --- |
| Decision ID | D004 |
| Date | 2026-12-18 |
| Status | Approved by the project owner |
| Context | The audit includes organizer obligations, scored characteristics and engineering proposals. |
| Alternatives considered | No separate alternatives review was supplied. |
| Selected decision | Distinguish mandatory organizer requirements (P0), scored characteristics (P1), proposed engineering enhancements (P2) and unresolved classifications (TBD). Label engineering interpretations and unresolved questions explicitly. |
| Justification | Priority and source provenance must remain visible during review. |
| Supporting evidence | Project owner's T01 request, Sections 2 and 4, the supplied audit's [classification system](01_REQUIREMENTS.md#3-classification) and the [PDF cross-check](01_REQUIREMENTS.md#17-independent-source-cross-check). |
| Trade-offs | Each classification needs supporting evidence and review. |
| Risks | Unverified labels could overstate organizer obligations. Preserve the PDF's wording for guidance and record unresolved details for later verification. |
| Affected tasks | T01–T12 |
| Conditions for reconsideration | Update classifications when official source evidence or organizer clarification changes their basis. |

## D005

| Field | Record |
| --- | --- |
| Decision ID | D005 |
| Date | 2026-12-18 |
| Status | Approved by the project owner |
| Context | T01 establishes requirements before research and design stages. |
| Alternatives considered | No separate alternatives review was supplied. |
| Selected decision | Defer innovation selection to T07, architecture to T09 and technology-stack finalization to T10, following the preceding research and evaluation stages. |
| Justification | Selection requires evidence and documented evaluation under the approved roadmap. |
| Supporting evidence | Project owner's T01 request, Section 4, and the master tracker. |
| Trade-offs | Design choices remain open while the evidence is collected. |
| Risks | Proposed mechanisms in analysis could be treated as finalized decisions prematurely. |
| Affected tasks | T01–T10 |
| Conditions for reconsideration | Follow the relevant roadmap stage and record its approved decision with supporting evidence. |

## D006 | Level 1 delivery, 24 December 2026

The team requested reuse of the supplied working Python implementation, fixes for diagnosis and a local combined dashboard, with redesign deferred. Keep the symbolic planner, typed read-only snapshots and SQLite demonstration. Serve the existing report on loopback. The trade-off is an explicit adapter contract for provider exports. The agent has no remediation authority. See the technical design and the Level 1 development log.

## D007 | Investigation studio, 24 December 2026

The team requested an original, multi-view interface with Blender interaction on a new branch. Keep the reviewed Python diagnosis engine and serve a new browser client on loopback. The catalog, report and recovery routes are read-only. The interface separates selection, diagnosis, chronology and evidence. Use local assets and a graphics fallback for machines without WebGL. Static exports remain a separate CLI feature.

## D008 | Guided homepage, 24 December 2026

Separate the homepage from the case catalog. The illustrated parcel walkthrough uses a bundled SQLite example and links to its computed report. Educational descriptions live in the browser only. The engine never uses them for diagnosis.

## D009 | Single application, 24 December 2026

The team requested removal of the original frontend after integration checks. Studio is the only application. Portable HTML exports now use a separate document template for offline review. The scroll prompt and chapter transitions use whitespace. Pointer focus brackets highlight controls.

## D010 | Level 2, 27 December 2026
The user requested implementation of the full seven-mission proposal, including local pipeline integration, hybrid reasoning, recommendation verification and a decision-only gate. See ROADMAP.md. Use optional loopback inference and analytical predictions to preserve offline fallback and avoid data egress or applying changes. No publishing authorized.

## D011 | Reviewed Level 2 publication, 28 December 2026

The team explicitly authorized committing and pushing the verified release. Publish level2/remediation-approval from 1f604f8, preserving main and frontend/investigation-studio. Include the reviewed sample packages and engineering report. Exclude private journals, telemetry databases, uploads and credentials. Keep the running website separate.

## D012 | Level 2 hardening, 28 December 2026

The owner requested the five changes in the 28 December gap review. Extend the existing local design with identifier masking before persistence, typed numeric alerts, bounded model input during planning, operator-configured read-only sources and ranked proposals. Keep the symbolic verifier and the decision-only gate. Approval grants no execution authority. No remote model or production credentials are required. Use an isolated review branch, preserving the submitted baseline.

## 29 December 2026 | GPU planning trial

D013 extends D012 with a single schema-constrained read per planning round. Preserve the symbolic default, local-only model, two-call limit and independent evidence gate. Submit for review against level2/hardening only.

## D014 | 29 December 2026

The owner requested the follow-up evaluation, performance work, packaging and rehearsal. Keep the existing architecture. Limit only the new rehearsal launcher to one local selection per investigation. D013 remains available with two calls. Keep ambiguous alerts inconclusive. See [trial](../../TRIAL.md).
