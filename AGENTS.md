# Working on Drishti

These instructions apply throughout the repository.

1. Read the [master tracker](docs/drishti/00_MASTER_TRACKER.md) before starting any task. Identify its status, dependencies and completion criteria.
2. Read the relevant task documents and the [decision log](docs/drishti/DECISION_LOG.md).
3. Implement features only after the necessary design decisions have been approved.
4. Propose architectural changes explicitly and record approval and rationale in the decision log before acting on them.
5. Report research findings, benchmarks, citations and test results only when supported by verifiable evidence. Never fabricate them.
6. Label assumptions and distinguish them from verified facts.
7. Maintain traceability from requirements through design decisions to implementation changes and test evidence.
8. Update the relevant documents and tracker when making authorized changes.
9. Verify every completion criterion and link its evidence before marking a task Completed.
10. Record blockers and unresolved dependencies in the [blocker register](docs/drishti/BLOCKERS.md). Identify open questions separately from confirmed blockers.
11. Introduce a framework or dependency only when the task requires it.
12. Never commit secrets, credentials, personal information or restricted incident data.
13. Respect the hackathon's original-work and implementation-period restrictions. Confirm applicable organizer guidance before starting work whose eligibility is uncertain.
14. Treat the official hackathon problem statement as the authoritative requirements source.
15. Preserve human-authored work. Report a conflict and obtain authorization before overwriting it.

Drishti investigates incidents read-only and stops at a human approval gate after recommending remediation. It must never autonomously modify investigated infrastructure, code, configuration or data.

Human approval records a decision only. The investigating agent remains read-only and cannot apply changes even after human approval.
