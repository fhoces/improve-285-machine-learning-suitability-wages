# Code and results

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

## Inputs, not included

| Place in `inputs/` | File | From |
|---|---|---|
| `package/` | `cf_report_DWAS_input.csv`, `cf_report_DWAS_physical_input.csv`, `cfProcessor_AEAPnP.py` | openICPSR 114436 V1 |
| `onet/` | `db_22_1_text.zip`, `db_21_3_text.zip` | O*NET database releases |
| `bls/` | `national_M2016_dl.xlsx` | inside `oesm16nat.zip` of the BLS |

Addresses and hashes are in `inputs/SOURCES.tsv`. The authors' script is read only for the three thresholds of Figure 1. It is not run.

## Files

- `code/sml.py`: the steps. `code/run_all.py`: runs them, the checks and the tests that must fail. `code/targets.tsv`: printed values with their place.
- `out/checks.txt`: every check. `out/choices.tsv`: every choice. `out/occupation_scores.tsv`: our scores. `out/counts*.tsv`: rows at each step.
- `out/diagnostics.tsv` and `out/figure2.txt`: made after the result was known, to explain the miss.
- `test/`: the scripts behind them, and a test of the wage step on made-up numbers.
- `log/frozen.txt`: the choices written down before any result.
