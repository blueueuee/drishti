# Drishti

Drishti is a student project for the **Self-Healing Platform** problem statement at **IIT Madras SHAASTRA 2027**. The objective is to build a read-only incident investigation framework that uses evidence to diagnose failures, explains the basis for its diagnosis and recommends remediation. Its work ends at a human approval gate. Drishti must never autonomously modify investigated infrastructure, code, configuration or data.

The official hackathon problem statement is the authoritative requirements source. The team records its verified interpretation in the requirements matrix during T01. The authoritative project record is the [blueueuee/drishti GitHub repository](https://github.com/blueueuee/drishti).

Human approval records the reviewer's decision only. The investigating agent remains read-only and cannot apply changes even after approval.

## Repository guide

| Location | Purpose |
| --- | --- |
| [AGENTS.md](../../AGENTS.md) at the repository root | Persistent working instructions for AI assistants. |
| [docs/drishti/README.md](README.md) | Project overview and handoff procedure. |
| [00_MASTER_TRACKER.md](00_MASTER_TRACKER.md) | Current task, dependencies, completion criteria, evidence and progress history. |
| [DECISION_LOG.md](DECISION_LOG.md) | Decisions, their rationale and conditions for revisiting them. |
| [BLOCKERS.md](BLOCKERS.md) | Open questions, dependencies and confirmed obstacles. |
| Numbered files 01 through 12 in this directory | One deliverable per stage, linked below. Each starts empty until work on its stage is undertaken. |

## Development methodology

| Stage | Work product |
| --- | --- |
| T01 — Requirements extraction | [01_REQUIREMENTS.md](01_REQUIREMENTS.md) |
| T02 — Deep research | [02_RESEARCH_LOG.md](02_RESEARCH_LOG.md) |
| T03 — Prior-art comparison | [03_PRIOR_ART_MATRIX.md](03_PRIOR_ART_MATRIX.md) |
| T04 — Research gap identification | [04_RESEARCH_GAPS.md](04_RESEARCH_GAPS.md) |
| T05 — Innovation development | [05_CANDIDATE_INNOVATIONS.md](05_CANDIDATE_INNOVATIONS.md) |
| T06 — Critical evaluation | [06_INNOVATION_EVALUATION.md](06_INNOVATION_EVALUATION.md) |
| T07 — Innovation selection | [07_FINAL_INNOVATION.md](07_FINAL_INNOVATION.md) |
| T08 — Algorithmic framework | [08_ALGORITHMIC_FRAMEWORK.md](08_ALGORITHMIC_FRAMEWORK.md) |
| T09 — System architecture | [09_SYSTEM_ARCHITECTURE.md](09_SYSTEM_ARCHITECTURE.md) |
| T10 — Pre-development specification | [10_IMPLEMENTATION_SPEC.md](10_IMPLEMENTATION_SPEC.md) |
| T11 — Implementation | [11_DEVELOPMENT_LOG.md](11_DEVELOPMENT_LOG.md) |
| T12 — Evaluation and demonstration | [12_EVALUATION_REPORT.md](12_EVALUATION_REPORT.md) |

## Responsibilities

| Contributor | Responsibility |
| --- | --- |
| ChatGPT | Help extract requirements, synthesize cited research, compare candidates and draft reviews. Record findings and outstanding questions in the corresponding deliverable. |
| Codex | Inspect the repository, maintain documentation and verify changes. Carry out authorized implementation and tests within the permitted period. |
| Antigravity | Use the same tracker to take on assigned design, development or verification work. Return changes and supporting evidence to the repository. |
| GitHub | Preserve the shared version history, task evidence and decision record across tools and contributors. |
| Human developers | Assign work, review evidence, approve decisions and resolve organizer questions. A human decides how to act on a remediation recommendation. |

## Resuming work

1. Open the latest shared revision and read the [master tracker](00_MASTER_TRACKER.md). Identify the active task and its dependencies.
2. Read the repository instructions, task deliverable, affected decisions and open questions. For T01, obtain the official problem statement and record its version or date and source before verifying requirements.
3. Work within the authorized task and hackathon period. Give requirements stable identifiers and carry them into decisions, changes and test records. Cite source sections, commits or reproducible results and label assumptions.
4. Save the deliverable and its evidence. Log decisions with a D-number and unresolved questions or blockers with a register ID. Link each entry to affected tasks.
5. Before handing off, update the task status, completion count, date and history in the tracker. A task becomes Completed only after its criteria have been verified. Commit authorized changes so the next contributor can resume from GitHub.
