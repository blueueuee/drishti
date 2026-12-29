# Level 2 peer handoff

Use the level2/hardening branch for development. This folder contains the audited source snapshot with fresh report packages and the recorded demo. The repository root contains the editable Python implementation, README, design PDF, presentation PDF, audit and verification scripts.

## Start

```bash
git clone --branch level2/hardening https://github.com/blueueuee/drishti.git
cd drishti
python -m unittest discover
python server.py --open
```

On Windows, `Start_Drishti.cmd` also starts the local UI. Use a separate branch for changes and submit a pull request into level2/hardening. Keep main intact.

## Immediate priorities

1. Rehearse the complete workflow, including reinvestigation, approval, rejection and offline exports on the target laptop.
2. Improve model-assisted investigation and measure accuracy, latency and fallback separately. Retain deterministic evidence verification.
3. Test independently authored unfamiliar incidents and evaluate adaptive versus fixed evidence selection.
4. Prepare a read-only adapter for the organizer environment once the official schema is available.

See [AUDIT.md](../AUDIT.md) for measured results and limitations, [README.md](../README.md) for operation, and [master tracker](../docs/drishti/00_MASTER_TRACKER.md) for project status. T11 and T12 remain under review pending target-machine rehearsal, eligibility confirmation and live evaluation. Use synthetic or masked data only. Approval must never execute a remediation. The bundled ZIP is a fixed audit snapshot, while the branch is the evolving source of truth.
