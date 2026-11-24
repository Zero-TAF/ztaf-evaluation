# ztaf-evaluation

The behavioural-verification reference for the Zero-Trust Agent Framework: baselines, decision-level drift, off-mandate rates, canary trips — and the **ztaf-eval** CLI.

| Field | Value |
|---|---|
| Authority | Reference — normative requirement: [ztaf-spec](https://github.com/Zero-TAF/ztaf-spec) (ASM-4, SEC-12); metric definitions: `docs/metrics.md` |
| Tier | T5 (assurance) |
| Wave | W5 |
| Version | 0.1.0 |
| Status | Active |
| Licence | MIT |

## What this repository owns

- `ztaf_evaluation/behavior.py` — `baseline()` and `check()` over evidence exports: per-class decision rates, rule-distribution drift (total-variation distance), off-mandate rate, canary trips, an `ACTIVE` / `INSUFFICIENT DATA` verdict for the TG-3 behavioural-verification requirement.
- `ztaf_evaluation/cli.py` — `ztaf-eval baseline --store …` and `ztaf-eval check --store … --baseline … [--canary-hashes …]`.
- `docs/metrics.md` — the formulas and the operational rules (baselines come from shadow mode, alarms route to oversight, thin data never claims ACTIVE).
- `tests/` — 6 tests: counts, nominal, drift alarm, off-mandate alarm, canary trip, insufficient-data honesty.

## What this repository does not own

- The evidence records it reads — [ztaf-evidence](https://github.com/Zero-TAF/ztaf-evidence); the normative requirement — [ztaf-spec](https://github.com/Zero-TAF/ztaf-spec); the audit verdict — [ztaf-conformance](https://github.com/Zero-TAF/ztaf-conformance).

## Running

```bash
python -m unittest discover -s tests -v
python -m ztaf_evaluation.cli baseline --store evidence-export.json
python -m ztaf_evaluation.cli check --store evidence-export.json --baseline baseline.json
```

Standard library only.
