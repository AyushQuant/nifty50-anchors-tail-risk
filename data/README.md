# Replication inputs and data access

Place the following locally obtained files here (they are deliberately gitignored):

1. `master_with_ovi.csv`: extracted from the study's original QRD2027_OVI_research.zip at `QRD2027/options/master_with_ovi.csv`. This combines NIFTY 50 and India VIX closes, return features, 252-session anchors, and OVI constructed from options trading volumes. The 2009–2026 index history provides the prior-session lookback; options analysis covers 2011–2026.
2. `archived_benchmarks.csv`: from the original QRD2027_Manuscript_H3_Revised.zip at `forecast/archived_benchmarks.csv`. Contains archived historical simulation and Student-t GARCH conditional-quantile forecasts with matched targets, used for comparison only.

The corresponding author holds the source snapshots and derived inputs. Access must follow NSE, Yahoo Finance, Upstox and any applicable market-data/vendor terms. The full raw derivatives archive is not bundled; source terms and access must be separately confirmed. The data-quality reports and available code document provenance, transformations, limitations and reconstruction procedures.

Public source entry points include:
- NSE derivatives reports: https://www.nseindia.com/all-reports-derivatives
- NSE India VIX: https://www.nseindia.com/static/products-services/indices-indiavix-index
- Yahoo Finance: https://finance.yahoo.com/
- Upstox: https://upstox.com/

Run from the root with `python run_replication.py --master path/to/master_with_ovi.csv --benchmarks path/to/archived_benchmarks.csv` if the inputs live elsewhere. Do not upload data unless permitted; please request authorized reviewer access from the corresponding author.

## Frozen input hashes (SHA-256)

- `master_with_ovi.csv`: `100fc4085d1ff57164219fbdcc1aa9b5067cda76bcffcc68bce14952cb744394`
- `archived_benchmarks.csv`: `5502cc00f2c88ce4d2e19f4d0a3e00cfc920136d39bb705135bcfc8c89d33d5f`
