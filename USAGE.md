# Usage declaration | Drishti Level 2

29 December 2026 · Team JUPYTER · RSEO symbolic 4.0 · Python 3.12 on Linux. Standard library runtime, SQLite and local Studio. No cloud service, token, API key, remote repository read or runtime LLM in the released evaluation. RSEO is the team's deterministic symbolic planner, without trained weights, stochastic sampling or a runtime prompt. The producer randomizes pseudonymous batch IDs and uses relative dates. The bundled evaluation is frozen.

| Source | Investigations | Uncached scoped tool reads |
|---|---:|---:|
| Original | 14 | 167 |
| SQLite | 8 | 69 |
| Strict evidence probes | 20 | 186 |
| Frozen challenge | 21 | 218 |
| Total | 63 | 640 |

Each primary case used one symbolic investigation and a budget ceiling of 50. Runtime tokens, external calls and local model calls were zero. In addition, 126 file-integrity scans read 223,724 bytes. They supply snapshot fingerprints only and contribute no claim evidence. Ingestion, serving, review storage, integrity checks and rendering are outside scoped tool counts. The packaged usage.json lists all incidents. Timing covers the diagnosis, excluding UI, packaging and setup. Other diagnostic comparisons and QA are separate runs.

## Optional local inference

When explicitly configured with --model TAG, advisor.py requests up to two calls to the local Ollama service at 127.0.0.1:11434 with temperature 0, seed 41, maximum 96 generated tokens and JSON output. The exact prompt, model alias, options and returned counts appear in advisor. Unavailable counts are null. The model selects from proposed hypothesis IDs and allowed evidence reads during investigation. It cannot supply an action or overrule evidence. Pin an installed model version and check its license before enabling. The checked release uses no installed model. Tests cover a mock response and fallback.

## Authorship and attribution

Team JUPYTER used OpenAI ChatGPT and Codex for research, planning, software, generated data, testing, documentation and visual materials. Authoring model versions and total authoring tokens were not exposed. Runtime zero does not describe development usage. GitHub and Unstop informed development. Python uses the PSF license and SQLite is public domain. Anton is bundled with its OFL in studio/OFL.txt. Blender was used for the team's optical asset. ReportLab and PDF utilities prepared and checked the design document. The earlier release used Node and Playwright. The audit also exercised Chromium on Linux with Playwright 1.62.1. They are not required to run the default app. No vendor data or external model weights are distributed.

## Separate QA experiment, excluded from the 63 packages

Qwen3-0.6B Q4_K_M (Qwen and Unsloth, Apache-2.0) via tripilot-model-qwen 0.1.0-alpha.1, node-llama-cpp 3.22.5 on Linux CPU, loopback only. Seed 41, temperature zero, context 4096 and 48 generated tokens maximum in the test adapter. The two three-case comparisons used six planner and six classifier invocations. The server counted 2,218 tokens with JSON grammar and 2,073 with constrained schema, 4,291 combined. A timed-out client records unknown consumption even though server counts are available. Earlier setup included one 42-token smoke test and an interrupted pilot with incomplete token counts. No model weights are shipped. The audit bundle includes the experimental scripts and logs under verification. The application uses no extra packages by default. Hypothesis 6.179.0, Playwright, Chromium, ReportLab and FFmpeg supported evaluation or presentation only.

## 29 December 2026 | GPU planning trial

The separate [Windows GPU evaluation](GPU_REVIEW.md) used 84 local Ollama calls, 29,366 reported tokens and 1,209 scoped evidence reads across 150 synthetic runs. No external service calls. These counts exclude exploratory trials, the separate fallback check and UI tests. The 63-case release totals above are unchanged.

## Windows rehearsal candidate | 29 December 2026

The new 63-report symbolic rebuild used 640 reads, 126 integrity scans (275,102 bytes), zero model calls and zero tokens. This replaces the older byte count for this build only. See approvals/usage.json in the ZIP.

Separate evaluation runs on the same local Qwen3 4B installation and settings documented in GPU_REVIEW.md, with the call cap varied as recorded below. No cloud inference or external API calls.

| Scope | Investigations | Scoped reads | Local calls | Reported tokens |
| --- | ---: | ---: | ---: | ---: |
| 13 probes at caps 0, 1 and 2 | 39 | 276 | 21 | 8,078 |
| 25 comparisons, fixed, adaptive and one-call | 75 | 669 | 21 | 9,572 |
| Standalone synthetic fanout example | 1 | 11 | 1 | 462 |

See verification/rehearsal_caps.jsonl, verification/one_call.jsonl and verification/qwen_example. Repeated tests, browser rehearsals and developer sessions are outside these counts. Record the actual exported usage for every live case. Ollama 0.40.26 serves qwen3:4b Q4_K_M locally. The prompt, allowed menu and options are in the example trace. Model weights are not distributed.
