# Psychological Anchors and Financial Tail Risk
### A Behaviourally Augmented Framework for Value-at-Risk Forecasting in Indian Equity Markets
QRD 2027 · IIT Bombay · Phase 1

Start with [the audit](documentation/data_quality_report.md), [field definitions](data/processed/data_dictionary.csv) and [the executed EDA notebook](notebooks/exploratory_analysis.ipynb). The Excel workbook is a static export of Python results. The CSV retains calculation precision. Use eligible252 for the primary complete sample and keep date ordering intact.

## Rebuild from the frozen inputs
Use Python 3.11 or 3.12 from this directory.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sh run.sh
jupyter lab notebooks/exploratory_analysis.ipynb
```

The rebuild works offline after dependency installation. It checks saved inputs against documentation/sources.csv, reconstructs the data and outputs, verifies the workbook, then regenerates the notebook with computed text and embedded figures. Run python scripts/fetch.py --download only to restore missing inputs when permitted by the provider. It stops on HTTP errors and changed bytes. Vendor revisions or changing JSON metadata may prevent exact restoration. Preserve the snapshot. Check provider redistribution terms before external publication.

## Navigation
The [inventory](documentation/files.txt) lists every project file. In tables, n means NIFTY and v means VIX when prefixed to provider names. The coverage table counts raw records including duplicate rows. Annual counts follow validation. Reconciliation records all prices, auxiliary calendar evidence, vendor ranges and source decisions. Target audit gives each next date and elapsed calendar days. States includes pooled 1% and 5% cutoffs as event counts plus a fixed −2% threshold. Samples gives the cutoffs. All outputs are descriptive.

## Empirical continuation

See [the empirical report](empirical/findings.md) and [forecast replication guide](empirical/README.md).
