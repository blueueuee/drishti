# Usage declaration — Drishti Level 1

Runtime model: RSEO symbolic 3.1 (Level 1 revision). One symbolic inference per investigation; no trained model, LLM invocation, prompts, seed, API key or runtime external service. Tool calls are uncached scoped telemetry reads, including empty or unavailable responses. Default budget 50 reads (3–100 configurable), deadline checked before new reads. Runtime tokens and external API calls: zero for every evaluation row.

## Measured usage

Python 3.12.10 on Windows; measurements from generated/measurements.json and generated/strict_evaluation.jsonl.

| Suite / policy | Exact matches | Symbolic runs | Reads | Wall ms | CPU ms | Max traced bytes |
|---|---:|---:|---:|---:|---:|---:|
| Original / adaptive | 14/14 | 14 | 167 | 371.77 | 265.62 | 254910 |
| Original / latest | 12/14 | 14 | 148 | 212.83 | 203.12 | 47786 |
| SQLite / adaptive | 8/8 | 8 | 63 | 119.06 | 125.00 | 227595 |
| probes / adaptive | 20/20 | 20 | 183 | 261.78 | 234.38 | 40914 |

The 63 primary example diagnoses used 631 reads across 63 symbolic runs. Full comparisons are separate evaluation runs. The local server binds to loopback only. RSEO is the team label for the rule engine and planner. Version 3.1 adds separate volume and freshness checks, event ordering and preservation of empty evidence tables. pypdf was used to revise the submitted PDFs.

Original scores use class + status; strict suites use status and exact rule/asset/run and required scoped references. Original results use 50 reads per incident; strict rows use 12. Full per-case metrics accompany each diagnosis; the benchmark and strict evaluation include additional baselines. Wall and process CPU totals cover investigation and trace construction, not startup, simulator execution or report rendering. Peak traced allocation is not total resident memory. Timings vary across machines.

## Reproducibility and attribution

Python standard library only at runtime. No random behavior or runtime prompts. SQLite executes synthetic pipeline queries; logical times are deterministic. The frozen challenge is synthetic and retains its original labels, including one untyped healthy alert the stricter policy declines to clear. It is not a blind production benchmark.

OpenAI ChatGPT and Codex agents substantially assisted research, design, code, data generation, testing and documentation. Complete authoring model deployment versions and authoring token totals were not exposed. Zero token usage refers only to runtime. Development included research and GitHub access. No customer data was used. The Python standard library is available under the Python Software Foundation License. ReportLab and fonts were used to prepare PDFs; they are not required or bundled at runtime. The organizer problem statement and FAQ define scope. No claim of being the first to invent lineage analysis, active diagnosis, or causal troubleshooting is made.
