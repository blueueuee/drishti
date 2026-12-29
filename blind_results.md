# Independent scenario and deferral review

29 December 2026 · T12 · Drishti 2.1 baseline 83c92d7

## Independent scenario checks

Run `python -m unittest -v test_independent` from the project root. Four test methods exercise 74 subcases using the public package function. Expected classes were assigned from synthetic operational conditions before running the tests. The scenario writer used the published input schema, field vocabulary and example output format. No sample generation functions, expected-answer files, rule registries or internal ranking logic were used. This is a separate reviewer in the same project context. It is neither an external certification nor unseen organizer data.

- Nine isolated volume failures use one example each of queue delay, schema incompatibility, join fanout, cloud quota exhaustion, expired access, memory pressure, API throttling, null-limit violation and post-revision exceptions.
- Nine related cases change identifiers, reorder telemetry and add unrelated errors from a different asset, partition and attempt. A plan must link to the relevant asset, attempt and evidence sources and remain unapplied.
- Each class has six separate variants with conflicting observations, absent controls, missing producer selection, reversed effect timing, insufficient measured loss or inconsistent target metrics. Each must ask for evidence and withhold changes.
- Two additional cases put the configuration or revision change four seconds after the peak or exception but before the output block. These hold the result to a stricter chronology check.

Before correction the first 72 passed. Both additional cases produced high-confidence proposals. In F9 the exception at 09:03:30 UTC preceded the revision change at 09:03:34 UTC. The claimed event order was reversed. In F6 the later memory limit did not establish the active limit at the measured peak. After the timing correction, all 74 checks passed, including both regression cases. These correlated variants test consistency under controlled changes. They do not estimate performance across arbitrary sources, new fault mechanisms or real environments.

## Review of all 39 withheld recommendations

The reviewer examined the generated approval records alongside the corresponding source snapshots from the 63-case baseline release at a 50-read ceiling. To reproduce the inventory, run `python release.py --out review-fresh` using an unused output path. Filter the incident list in usage.json by disposition “Investigate further”. Read approval.json and the corresponding inputs for each case. The groups below count each case once according to the main obstacle. C means challenge, P means probes. Bare numbers refer to the original samples.

| Main obstacle | Count | Cases |
|---|---:|---|
| Producer selection absent, invalid, conflicting or outside the valid interval | 9 | 11, C/after-cutoff, C/before-completion, C/contradictory-selection, C/lone-attempt-no-manifest, C/lone-attempt-wrong-id, C/two-possible-producers, P/manifest-mismatch, P/missing-manifest |
| Limit absent, contradictory or for another partition | 4 | C/conflicting-limit, C/other-partition-limit, P/conflicting-contract, P/missing-contract |
| Unmapped observation without a sufficient contract | 3 | 14, C/historical-decoy, P/unmapped-observation |
| Observed count equals the allowed count | 2 | C/equal-count-does-not-explain-failure, P/healthy-contract |
| Expiry and policy denial both plausible | 1 | P/two-explanations-one-denial |
| Missing, mismatched, mistimed or insufficient effect or transfer | 9 | C/missing-transfer, P/different-mechanism, P/effect-after-consumption, P/effect-before-observation, P/effect-from-old-run, P/insufficient-transfer-delay, P/no-effects, P/quarantine-does-not-explain-delay, P/too-short-to-explain-delay |
| Missing target or unspecified measurement contract | 3 | C/missing-target, P/unknown-signal, C/healthy-on-sla |
| Conditional volume explanation leaves freshness unresolved | 8 | C/newest-failure-is-unrelated, C/one-over-limit, C/one-unresolved-branch, C/parallel-independent-faults, C/selected-retry, C/unaffected-shortcut, C/unaffected-shortcut-reordered, C/untrusted-description |

The first seven groups are 31 inconclusive investigations. The last eight include seven diagnoses and one partial diagnosis. All eight have 391 of 724 expected rows and 12 minutes of delay against a five-minute SLA. Their evidence does not establish how the fault accounts for the delay. Request a measured late transfer or publication delay and retain the supported volume finding. For the partial case also obtain the required column count. For cases with no known mechanism, collect explicit operational limits and effect records before recommending changes.

Withholding a change was defensible in each group. This is an advisory assessment and does not establish that every possible diagnostic path was exhausted. C/healthy-on-sla remains disputed for detection scoring. Both recorded delivery measures meet their limits (724 of 724, five minutes against five allowed), yet the source omits the alert kind. A delivery-only evaluator may expect clearance. A generic agent cannot dismiss a potentially different unmeasured alert. Resolve by documenting the sender contract and requesting an explicit signal kind. Keep the original benchmark unchanged.
