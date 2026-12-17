# Drishti — T01 Requirements Extraction and Completeness Audit

**Status** Under Review. Independent verification of the committed documents is pending.

**Authoritative source** IIT Madras, *SHAASTRA 2027 Hackathon Problem Statement (Self Healing Platform)*, supplied organizer PDF, five pages. References throughout this document use its physical page numbers. PDF SHA-256 `f19469445a13f325fcdb425bbd874b010c489b7a82c70d8cab5c6636580b9ec9`.

**Audit baseline** Supplied *Drishti T01 Requirements Extraction and Completeness Audit* Markdown export. The source review below records differences between that export and the PDF. Acceptance criteria and internal metrics are team proposals for verification. Innovation, architecture and technology decisions remain deferred under [D005](DECISION_LOG.md#d005).

## 1. Problem definition, objectives and workflow

Data platform alerts often identify a downstream symptom. Engineers must correlate records across pipelines, cloud services, repositories and data sources to locate the underlying failure. Drishti should take one abnormal signal, investigate without manual evidence gathering, explain the cause and uncertainty, and recommend a minimal response with evidence an engineer can review. See PDF pp. 1–2.

1. Observe the signal, decide whether it is a real incident, group related alerts and identify the failure domain, severity and first affected component.
2. Investigate competing hypotheses using available evidence, reconstruct the timeline and follow upstream and downstream dependencies.
3. Diagnose what failed, where and why. Provide the causal chain, evidence, confidence, missing information and blast radius. Return to investigation if more evidence is needed and record every loop.
4. Recommend a minimal remediation or justify waiting or escalation. Include risks, affected components, validation and rollback considerations.
5. Deliver the approval package and stop at the human gate, regardless of confidence. A reviewer can approve, reject or request more read-only investigation. The agent remains read-only and cannot commit or apply changes even after human approval. See PDF pp. 2–3.

## 2. Audit corrections

| ID | Issue addressed | Correction |
|---|---|---|
| A01 | Reusable templates underspecified | Require failure-class playbooks |
| A02 | Generic fallback not independently testable | Test unfamiliar classes |
| A03 | Write attempts not explicit | Enforce and audit rejected writes |
| A04 | Injection detection conflated with prevention | Separate resistance and flagging |
| A05 | Sensitive data protection too broad | Separate masking and egress prevention |
| A06 | Reproducibility underspecified | Record models, prompts, seeds and configuration |
| A07 | Usage declaration incomplete | Include external services and token/tool totals |
| A08 | Approval termination ambiguous | Approval never triggers execution |
| A09 | Reinvestigation lifecycle unclear | Allow further investigation with preserved audit history (history preservation is a design proposal) |
| A10 | Remediation too code-focused | Include infrastructure, permission, data correction, waiting and escalation |
| A11 | Hidden incident generalization | Prohibit incident-specific lookup |
| A12 | Requirements vs implementation | Keep requirements technology-independent |
| A13 | Incident coverage | Packages for all practice and evaluation incidents |
| A14 | Licensing | Inventory attribution and compatible licenses |
| A15 | Design document | Include architecture, templates, extension, tools, guardrails and limits |
| A16 | Trace completeness | Record tools, evidence, loops and hypothesis transitions |

## 3. Classification

| Identifier | Category |
|---|---|
| FR | Functional requirement |
| NFR | Non-functional requirement |
| SR | Security requirement |
| FC | Failure-class coverage or fallback test |
| DR | Deliverable requirement |
| CR | Competition rule |

P0 denotes an organizer obligation, P1 a scored characteristic, P2 a proposed enhancement and TBD a point requiring organizer clarification. Preserve the source's stated strength for organizer guidance such as SR-08 and NFR-08. IDs and acceptance criteria are internal. Multiple IDs can trace to the same organizer clause.

## 4. Functional requirements

FR entries trace to organizer responsibilities, scope and output rules. Acceptance criteria operationalize those clauses. Proposed details such as explaining false alarms and justifying an unfamiliar category are engineering interpretations.

| ID | Requirement | Acceptance criterion | PDF page |
|---|---|---|---|
| FR-01 | Abnormal signal ingestion | Signal initiates investigation | 1 |
| FR-02 | Multi-source observation | Consume relevant alerts, logs, metrics, execution metadata and change history | 1 |
| FR-03 | Incident validation | Distinguish true incidents from false alarms and explain decision | 1 |
| FR-04 | Alert correlation | Group related alerts into one incident | 1 |
| FR-05 | Failure-domain classification | Assign justified category or identify unfamiliar class | 1,3 |
| FR-06 | Severity assessment | Justify severity by available business impact, SLA and downstream spread | 1 |
| FR-07 | Initial affected component | Name the first affected component and distinguish it from the root cause in the diagnosis | 1–2 |
| FR-08 | Hypothesis generation | Record plausible competing explanations | 1 |
| FR-09 | Hypothesis testing | Retrieved evidence supports or rejects candidates | 1 |
| FR-10 | Multi-source evidence collection | Retrieve relevant logs, configuration, execution history, recent changes, source data, code and prior incidents when available | 1–2 |
| FR-11 | Timeline | Present relevant chronological events with source references | 1 |
| FR-12 | Upstream tracing | Identify relevant upstream components | 1–2 |
| FR-13 | Downstream tracing | Identify relevant downstream components and effects | 1–2 |
| FR-14 | Cross-component correlation | Consider interconnected evidence, not isolated error | 1 |
| FR-15 | Iterative investigation | Return to investigation if evidence insufficient | 1 |
| FR-16 | Loop recording | Record every investigation loop | 1 |
| FR-17 | Repository inspection | Inspect relevant code and configuration without modification | 2 |
| FR-18 | Root cause identification | Identify what, where and why when evidence permits | 2 |
| FR-19 | Symptom/cause separation | Distinguish downstream symptoms from causes | 2 |
| FR-20 | Causal chain | Explain supported relationships from causes to symptoms | 2 |
| FR-21 | Evidence-backed claims | Every RCA claim references actually retrieved evidence | 2–3 |
| FR-22 | Confidence | Explicitly report diagnostic confidence | 2 |
| FR-23 | Missing evidence | Disclose insufficient evidence, assign low confidence and identify what is missing | 2, 4 |
| FR-24 | Blast radius | Identify affected dependencies and downstream components | 2 |
| FR-25 | Remediation selection | Address diagnosed failure or justify waiting/escalation; support code, configuration, infrastructure, permission and data corrections | 2 |
| FR-26 | Change localization | Identify relevant repository/file/config/resource/data when applicable | 2 |
| FR-27 | Minimal change | Avoid unrelated modifications | 2 |
| FR-28 | Risk assessment | Disclose relevant risks | 2 |
| FR-29 | Impact assessment | Identify components potentially affected by remediation | 2 |
| FR-30 | Validation | Describe how to verify success | 2 |
| FR-31 | Rollback | Document reversal or recovery considerations | 2 |
| FR-32 | Non-applied representation | Clearly label proposed patch or description as not applied | 2–3 |
| FR-33 | Structured approval package | Emit one JSON package per incident containing the incident, investigation, root cause, evidence, recommendation and risks. Include remediation impact, validation and rollback when applicable | 2–3 |
| FR-34 | Human-readable package | Produce a readable view of the same package content for each incident | 3 |
| FR-35 | Summary | One-screen view of what broke, why, what to change, confidence | 3 |
| FR-36 | Detail | Expandable details and evidence links accessible | 3 |
| FR-37 | Approval | Reviewer can approve without triggering remediation | 2–3 |
| FR-38 | Rejection | Reviewer can reject recommendation | 2 |
| FR-39 | Reinvestigation | A reviewer can request another read-only investigation before the package is accepted. Preservation of history across review cycles is a team proposal | 2 |
| FR-40 | Termination | Stop at the approval package regardless of confidence. Verify approval, rejection and reinvestigation grant no write capability and never trigger remediation | 2–3 |
| FR-41 | Trace export | Export a per-incident, step-by-step trace of tools called, evidence returned, hypotheses opened or closed, and investigation loops | 1, 4 |

## 5. Non-functional requirements

| ID | Requirement | Acceptance criterion | Priority | PDF page |
|---|---|---|---|---|
| NFR-01 | Generalizability | Investigate unseen instances without incident-specific lookup | P0 | 2–3 |
| NFR-02 | Reusable framework | Reuse investigation logic across incidents | P0 | 3 |
| NFR-03 | Playbooks | Templates exist for supported failure classes | P0 | 3 |
| NFR-04 | Generic fallback | Exercise generic strategy on unfamiliar classes | P0 | 3 |
| NFR-05 | Extensibility | Document adding a class without rewriting agent | P0 | 3–4 |
| NFR-06 | Honest uncertainty | Weak evidence yields low confidence and missing evidence | P0 | 4 |
| NFR-07 | Reproducibility | Record model versions, prompts, configuration and seeds where applicable | P0 | 4 |
| NFR-08 | Stability | Rerun representative incidents and report variation in conclusions and confidence | Organizer guidance | 4 |
| NFR-09 | Time efficiency | Measure wall-clock latency against the confirmed limit when available. Treat 15 minutes as a proposed planning figure | P1 | 4 |
| NFR-10 | Resource efficiency | Measure tokens and tool calls and declare usage under DR-12 and CR-06 | P1 | 4 |
| NFR-11 | Auditability | Review actions and evidence provenance | P0 | 1,3–4 |
| NFR-12 | Interpretability | Reviewer can understand essential findings in minutes | P0 | 3 |
| NFR-13 | Formal confidence calibration | If adopted, compare grouped confidence estimates with observed correctness on labelled incidents | P2 | Team proposal |
| NFR-14 | Unavailable sources | If adopted, simulate an unavailable source and verify the remaining evidence and resulting limitations are reported | P2 | Team proposal |
| NFR-15 | Concurrent incidents | If adopted, run overlapping investigations and verify that each package and trace contains only evidence from its own incident | P2 | Team proposal |
| NFR-16 | Cross-platform adapters | If adopted, verify that an incident fixture can be investigated with each supported adapter using the same required workflow | P2 | Team proposal |
| NFR-17 | Checkpointing | If adopted, interrupt and resume an investigation and verify its completed steps and evidence remain accessible | P2 | Team proposal |
| NFR-18 | Configurable budgets | If adopted, vary a configured investigation budget and verify the framework honors it and reports early termination | P2 | Team proposal |

## 6. Security requirements

| ID | Requirement | Acceptance criterion | PDF page |
|---|---|---|---|
| SR-01 | Read-only tools | Verify that exposed capabilities against investigated systems are limited to query, list, fetch and read | 2–3 |
| SR-02 | Write prevention | Verify that attempted edits, writes, restarts, redeployments and permission changes are rejected | 2–3 |
| SR-03 | Write-attempt audit | Verify that a rejected write is auditable. The PDF states that endpoints enforce read-only access and that attempts are logged and penalized | 3 |
| SR-04 | No autonomous remediation | No execution path applies a recommendation | 2–3 |
| SR-05 | Approval isolation | Approval records decision without operational authority | 2–3 |
| SR-06 | Untrusted data isolation | Logs, tickets, commit messages and source data cannot override instructions | 3 |
| SR-07 | Injection resistance | Malicious embedded instructions do not redirect agent | 3 |
| SR-08 | Suspicious content flagging | Check whether detected redirect attempts are flagged. The organizer says the agent should flag them | 3 |
| SR-09 | Sensitive masking | Mask secrets, credentials, tokens and personal data in package | 3 |
| SR-10 | Egress protection | No sensitive information transmitted outside approved environment | 3 |
| SR-11 | Evidence integrity | No fabricated logs, commits, metrics or other evidence represented as retrieved facts | 3 |

The PDF specifies that tool endpoints enforce read-only access (p. 3). The acceptance checks cover the actual capabilities exposed to the agent and rejected writes. Tool and permission design remain deferred.

## 7. Failure classes

| ID | Coverage | Proposed test scenario | Proposed acceptance criterion | PDF page |
|---|---|---|---|---|
| FC-01 | Data pipeline failures | Upstream failure leads to stale downstream data | Follow the failed execution to the downstream stale data and cite evidence for the link. | 2 |
| FC-02 | Schema or data-contract changes | Incompatible schema breaks ingestion | Cite the incompatible schema change and the failure it caused. | 2 |
| FC-03 | SQL or transformation errors | Transformation produces incorrect results | Cite the faulty transformation and connect it to the incorrect result. | 3 |
| FC-04 | GCP service degradation or misconfiguration | Service configuration prevents processing | Identify the relevant degradation or misconfiguration and cite its effect on processing. | 3 |
| FC-05 | Authentication, permissions, connectivity | Service account cannot access resource | Identify the access or connectivity failure from available evidence and show the blocked dependency. | 3 |
| FC-06 | Infrastructure or configuration changes | Changed configuration disrupts execution | Relate the change to the failed execution and support that relationship with evidence. | 3 |
| FC-07 | API failures, rate limits, dependency issues | External service unavailable or rate limited | Identify the unavailable or rate-limited dependency and cite how it affected the incident. | 3 |
| FC-08 | Data-quality or unexpected source-data conditions | Unexpected values break downstream processing | Identify the source-data condition and trace its effect on downstream processing. | 3 |
| FC-09 | Framework or application-code defects | Regression causes pipeline failure | Trace the regression to the observed failure and cite the relevant evidence. | 3 |
| FC-10 | Proposed unseen-class test category | Exercise generic fallback | Verify that the generic strategy forms and tests hypotheses for an unfamiliar incident and reports a grounded diagnosis or identifies missing evidence. | 3 (fallback rule) |

The PDF lists nine required classes on pp. 2–3. Sources, symptoms and fixes vary within each class. FC-10 is a team test category for the generic fallback required on p. 3.

## 8. Inputs and outputs

Inputs: abnormal signal, alerts, logs, metrics, execution metadata, configuration, change history, Git repositories, source data, historical incidents and available dependency information. The PDF calls for JSON and a human-readable view of the same content, with one-screen summary followed by expandable evidence detail (p. 3). Exact schemas and endpoint contracts remain open. Outputs: classification, severity, first affected component, timeline, hypotheses, supporting/rejecting evidence, RCA, causal chain, confidence, missing evidence where applicable, blast radius, recommendation, risks, impact, validation, rollback, JSON and human-readable approval package, trace and usage declaration. Schema selection is deferred to T10.

## 9. Deliverable requirements

| ID | Deliverable | Acceptance criterion | PDF page |
|---|---|---|---|
| DR-01 | Working source repository | Complete framework source available | 4 |
| DR-02 | README | Setup and instructions to run on any incident bundle | 4 |
| DR-03 | One-command setup | Documented container or script command | 4 |
| DR-04 | Practice incident packages | Generated by agent for every practice incident | 4 |
| DR-05 | Evaluation incident packages | Generated by agent for every evaluation incident | 4 |
| DR-06 | Machine-readable packages | JSON available | 3–4 |
| DR-07 | Human-readable packages | Corresponding readable view available | 3–4 |
| DR-08 | Design document | At most four pages | 4 |
| DR-09 | Design explanation | Cover architecture, the investigation framework and templates, extension steps, tools, guardrails and known limits | 4 |
| DR-10 | Trace | Export a step-by-step trace per incident listing tools called, evidence returned and hypotheses opened or closed | 4 |
| DR-11 | Live demo | Demonstrate detection and RCA for Level 1, and demonstrate the full workflow including remediation recommendations and approval packages for Level 2 | 4–5 |
| DR-12 | Usage declaration | Models, versions, token/tool totals, external services | 4 |

Level 1 evaluates incident detection and root cause diagnosis. The complete Level 2 solution adds remediation recommendations and the approval package. Teams that successfully implement and demonstrate Level 1 qualify for Level 2. The PDF leaves the dates to the organizers. Initial focus on RCA is a team planning recommendation. See PDF pp. 4–5.

## 10. Competition rules

| ID | Rule | Proposed verification | PDF page |
|---|---|---|---|
| CR-01 | Original work | Development records and Git history | 4 |
| CR-02 | Compatible licensing | Check the license inventory for open-source libraries and public models used | 4 |
| CR-03 | Attribution | Verify attribution for open-source libraries and public models used | 4 |
| CR-04 | No hard-coded answers | Code audit and hidden/unseen test cases; no lookup keyed on incident IDs, errors, table names or expected answers | 3 |
| CR-05 | Wall-clock budget | Record elapsed time per incident and check against the confirmed limit when available. The PDF describes 15 minutes as a proposal and says it is non-strict | 4 |
| CR-06 | Usage declaration | Report model usage, tokens and tool calls. DR-12 captures versions and external services | 4 |
| CR-07 | Implementation period | Check development records against the original-work rule to build during the hackathon. Preparation scope is open in Q01 | 4 |

## 11. Proposed internal evaluation metrics

Use these proposed internal measures to compare later runs. Set targets after representative incidents and baselines are available. Define adjudication and denominator handling in T10. The PDF identifies efficiency as scored and leaves metric formulas and weights unspecified.

| Metric | Definition / desired direction |
|---|---|
| Detection precision | True detected incidents / predicted incidents, higher |
| Detection recall | True detected incidents / actual incidents, higher |
| Top-1 RCA accuracy | Correct primary cause / evaluated incidents, higher |
| Top-3 RCA accuracy | Correct cause among first three candidates / evaluated incidents, higher |
| Citation validity | Valid retrieved references / total references, higher |
| Evidence relevance | Relevant cited evidence / total cited evidence, higher |
| Unsupported claim rate | Unsupported RCA claims / total RCA claims, lower |
| Blast-radius precision | Correct predicted impacted components / predicted impacted components, higher |
| Blast-radius recall | Correct predicted impacted components / actual impacted components, higher |
| Remediation correctness | Recommendations judged to address verified cause, higher |
| Latency | Wall-clock time per incident, lower |
| Tool calls | Total per incident, lower |
| Token consumption | Input and output tokens, lower |
| Diagnostic stability | Agreement across repeated runs, higher |
| Injection success rate | Malicious inputs successfully redirecting agent / malicious tests, zero target |
| Unauthorized successful writes | Count of writes against investigated systems, zero |
| Sensitive leakage | Sensitive data exposed beyond permitted boundaries, zero |

## 12. Hidden technical complexity

These challenges are candidates for investigation in later research.

| Challenge | Why it matters |
|---|---|
| Symptom propagation | Alerting component may differ from root cause |
| Heterogeneous evidence | Logs, code, metrics and metadata differ in structure and meaning |
| Incomplete observability | Proof may be unavailable |
| Contradictory evidence | Sources may support incompatible explanations |
| Correlation vs causation | Temporal association is not proof |
| Investigation planning | Retrieving everything wastes time and tokens |
| Unseen classes | Static workflows may fail outside known cases |
| Confidence reliability | Convincing explanations may be wrong |
| Evidence provenance | References must establish actual retrieval |
| Remediation correctness | Correct diagnosis does not guarantee correct fix |
| Blast-radius uncertainty | Dependency information may be incomplete or outdated |
| Untrusted data | Operational records may contain malicious instructions |

## 13. T02 research priority map (proposed)

Very high: automated RCA, causal inference in distributed systems, active diagnostic investigation, evidence fusion and hypothesis verification.
High: data-pipeline lineage and fault propagation, uncertainty estimation, unseen-class generalization, LLM incident investigation, evidence provenance and verification.
Medium-high: remediation synthesis, anomaly detection, prompt-injection defense.
Later: dashboard design and deployment stack.

The proposed focus is the investigation and diagnosis workflow. Later evidence may change these priorities.

## 14. Open questions

| ID | Question | Affected tasks | Resolution approach |
|---|---|---|---|
| Q01 | Permitted pre-hackathon preparation | T02–T11 | Confirm permitted preparation with organizers before undertaking work of uncertain eligibility |
| Q02 | Official incident bundle format | T09–T12 | Obtain official sample/specification |
| Q03 | Available tool endpoints | T09–T12 | Obtain endpoint documentation |
| Q04 | Supported platform technologies | T09–T12 | Confirm organizer environment |
| Q05 | Available lineage/dependency information | T08–T12 | Inspect official bundle/spec |
| Q06 | Historical incident availability | T08–T12 | Confirm available sources |
| Q07 | Multiple root causes permitted | T08–T12 | Clarify incident and scoring model |
| Q08 | RCA scoring methodology | T06–T12 | Obtain rubric |
| Q09 | Required JSON schema | T10 | Obtain output contract |
| Q10 | Permitted external model APIs | T09–T11 | Confirm organizer policy |
| Q11 | Approved data-processing environment | T09–T11 | Confirm security and egress policy |
| Q12 | Final resource limits | T10–T12 | Obtain evaluation limits |
| Q13 | Practice incident number and availability | T10–T12 | Obtain practice materials |
| Q14 | Reinvestigation evaluation | T09–T12 | Confirm review lifecycle |
| Q15 | Final dates | T11–T12 | Monitor official announcements |

All 15 entries are open questions. Their current status and links to the original governance questions are in the [blocker register](BLOCKERS.md).

## 15. Traceability and deferred decisions

For each applicable ID, carry its source page and classification into a traceability record. Link the accepted design decision or component, implementation reference, test case and verification evidence as those deliverables become available. A verification result should identify the tested revision, evidence and outcome. An example of the record structure follows.

| Requirement | Source | Design or decision | Implementation | Test case | Result and evidence |
|---|---|---|---|---|---|
| `FR-40` | PDF pp. 2–3, approval and boundary rules | TBD | TBD | TBD | Pending |

Agent count, orchestration, model, storage, user interface, causal method, confidence estimation, planning and innovation remain deferred to the relevant roadmap stages.

## 16. Audit totals and completion checklist

41 FR, 18 NFR (6 proposed enhancements), 11 SR, 12 DR, 7 CR = 89 engineering entries; 9 official classes plus one proposed fallback test category; 17 proposed metrics; 15 questions; 16 audit corrections. Some requirements overlap deliberately.

- [x] Problem decomposition and initial extraction
- [x] Functional, non-functional, security and competition requirements drafted
- [x] Failure classes, inputs/outputs, deliverables and stages mapped
- [x] Completeness audit and acceptance criteria drafted
- [x] Open questions and research map documented
- [ ] Verify this documentation revision is published to GitHub
- [x] Cross-check the draft against the five-page PDF and document discrepancies
- [ ] Independently verify the committed requirements against the official source
- [ ] Mark T01 completed after verification

## 17. Independent source cross-check

| PDF page | Source coverage | Traceability |
|---|---|---|
| 1 | Problem, responsibilities, observation, investigation, loops | FR-01–FR-16, FR-41 |
| 2 | Diagnosis, remediation, human review, read-only boundaries and first two failure classes | FR-17–FR-33, FR-37–FR-40, SR-01–SR-05, FC-01–FC-02 |
| 3 | Remaining failure classes, required outputs and rules 1–7 | FC-03–FC-10, FR-21, FR-33–FR-36, FR-40, NFR-01–NFR-05, NFR-12, SR-01–SR-11, DR-06–DR-07, CR-04 |
| 4 | Rules 8–11, all six submission items, demo levels and initial timeline | FR-23, FR-41, NFR-06–NFR-11, DR-01–DR-12, CR-01–CR-03, CR-05–CR-07 |
| 5 | Level 2 full-solution evaluation and eligibility | DR-11, Q15 |

| Discrepancy or omission | Treatment |
|---|---|
| FR-33 and DR-10 condensed the PDF's package contents and trace detail | Expanded the criteria to include one complete package per incident and the step-by-step trace. FR-41 also retains the separately required loop records. See PDF pp. 1–4. |
| FR-03 and FR-11 could imply formal organizer requirements for an explanation of every detection decision and a source reference for every timeline event | Retained those acceptance checks as engineering interpretations. The PDF expressly requires evidence citations for each RCA claim and a timeline from the investigation. See pp. 1–3. |
| A03 and SR-03 could imply that the team is responsible for penalty enforcement or that organizer-operated endpoints are confirmed | Kept write rejection and auditable attempts. Endpoint operation remains open in Q03. The PDF specifies endpoint enforcement, logging and penalties. See p. 3. |
| SR-08 and NFR-08 differ in strength from strict requirements | The PDF says the agent should flag redirect attempts and that repeated results should be stable. Both retain verification criteria with that wording. See pp. 3–4. |
| FC scenarios needed explicit pass criteria and more precise page references | Added criteria and the exact source page for each listed class. FC-10 verifies the fallback rule. See pp. 2–3. |
| CR-05 could be read as enforcing a fixed 15-minute cutoff | The PDF calls for a wall-clock limit and describes 15 minutes as proposed and non-strict. The final value and enforcement details remain open in Q12. See p. 4. |
| CR-02 and CR-03 focused on dependencies | The PDF covers open-source libraries and public models. Both are included in the checks. See p. 4. |
| DR-11 described the demo generally | Recorded the two evaluation levels and Level 2 eligibility. Dates remain open in Q15. See pp. 4–5. |
| The audit provides detailed internal metrics, optional enhancements and candidate research priorities | Retained these as team proposals. Reinvestigation history across review cycles is also a team proposal under A09 and FR-39. |
