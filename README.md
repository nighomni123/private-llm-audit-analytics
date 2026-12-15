# Privacy-conscious AI for journal entry testing

**A duplicate payment is one investigation involving two entries.** An AI-generated workbook mixed those units and reported 50% precision for a rule that found every planted duplicate. This project shows how to catch that error, reproduce the checks and trace each result back to a synthetic ledger.

[Read the case study](docs/case-study.pdf) · [Open the exception workbook](reports/exception-report.xlsx) · [Inspect the scores](reports/metrics.json)

![Twenty planted events and their corresponding ledger entries](assets/detection-results.svg)

## What the numbers mean

The original 64K Hermes session produced 10,008 rows against a 10,000-row target. Eight two-entry events account for the difference. The reproduction retains the original population and corrects its scoring. All 28 labelled entries were flagged, with zero extra or missed entries. Entry precision, recall and F1 each reached 100% **on this single designed dataset**. The exercise measures rule behaviour under known conditions. It cannot establish fraud or estimate performance on client data.

![Workbook preview showing two rows per duplicate event](assets/exception-report-preview.png)

For example, filter the Exceptions sheet for JE009980 and JE009981. Trace both entries to the same vendor, account, amount and reference, then find the shared event in the [answer key](data/ground-truth.csv). A reviewer would need invoice and payment evidence before making a finding.

## What AI contributed

Hermes used a self-hosted Qwen4 model in a private Kaggle GPU session to develop standalone Python procedures inside the Audit Analytics workspace. The native application did not run these checks. Python performs detection locally and opens the answer key only for scoring. The original agent session transmitted prompts and selected synthetic tool output to external infrastructure. No client data is required.

![Execution and inference boundaries](assets/architecture.svg)

## Reproduce locally

Use Python 3.10 and the supplied synthetic files. No model, API key or GPU is required. Run the tests before regenerating the baseline to check the shipped artifacts.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python src/generate_ledger.py --seed 42
python src/audit_ledger.py
python -m unittest discover -s tests
```

The last two scripts overwrite the local CSV and report outputs. The workbook contains a summary and filterable exceptions. The tests verify seeded reproduction, masked references, a partial pair, a false alarm and agreement between the workbook and JSON.

## Further reading

- [Case study in Markdown](docs/case-study.md) and [rule definitions and scoring](docs/methodology.md)
- [System architecture](docs/architecture.md) and [privacy boundaries](docs/privacy-and-security.md)
- [Inference performance and agent failures](docs/performance.md)

Adapted from the synthetic experiment in Audit Analytics. [MIT licence](LICENSE).

## Reproduce the corrected population

[Download the corrected 10,000-entry workbook](reports/exception-report-10000.xlsx). The resumed session passed four focused tests. Its ledger and answer key matched the independent replay byte for byte. The workbook here uses the same scoring format as the baseline.

The resumed 128K session changed the background count to 9,972. Run the corrected version separately to preserve the original workbook. Each seed-42 population contains 20 planted events across 28 entries. This is a population correction, not an accuracy improvement due to context size.

```sh
python src/generate_ledger.py --rows 10000 --out-dir replay
python src/audit_ledger.py --ledger replay/synthetic-ledger.csv --truth replay/ground-truth.csv --out replay/exception-report.xlsx
```
