# Psychological Anchors, Options Trading Activity and the Limits of Tail-Risk Forecasting

**Evidence from NIFTY 50**  
Ayush Pal — QRD 2027 conference replication supplement

This repository accompanies an unpublished study of reference-point proximity, index-options trading composition and next-session Value-at-Risk (VaR) forecasting. The analysis uses a log put-to-call contract-volume ratio constructed from same-expiry, symmetric futures-relative out-of-the-money strike bands.

## Research and scope

- 3,960 valid daily association observations from 3 January 2011 to 29 December 2026.
- Monthly expanding-window, 5% conditional-quantile forecasts evaluated on 746 validation and 989 test outcomes (common model comparison dates).
- Conditional association estimates, put/call volume decomposition, paired quantile-loss comparisons, and retrospective non-inferiority sensitivity analysis.
- The approach contrast from four to one log percentage points below the recent 252-session high is associated with a 10.67% higher fitted geometric put-to-call ratio. The put and call components decline by 11.72% and 20.23% respectively.
- Behavioural augmentation did **not** reliably improve VaR forecasting in the comparisons. The revised parsimony question is exploratory and retrospective; the illustrative 1% loss tolerance is not a regulatory or prevalidated economic threshold.

## Repository structure

| Path | Contents |
|---|---|
| `association/` | OLS/HAC association models, sensitivity checks and volume decomposition |
| `forecast/` | Monthly quantile regression, solver and forecast scoring |
| `h3/` | Retrospective non-inferiority extension (legacy H3 folder name; H2 in manuscript) |
| `results/` | Reproduced coefficient tables, result summaries and four rendered figures |
| `pipeline/QRD2027/` | Earlier index and options-data collection, auditing and return-only benchmark code; data-quality notes |
| `data/README.md` | Data requirements, provenance, access restrictions and input locations |
| `run_replication.py` | Main offline replication entry point |
| `make_figures.py` | Four manuscript research figures |

## Reproduce the analysis

Python 3.12 was used for the offline checks (exact tested dependency versions are recorded in `requirements-tested.txt`). From the repository root:

```bash
python -m venv .venv
# Activate: .venv\Scripts\activate (Windows) or source .venv/bin/activate (macOS/Linux)
python -m pip install -r requirements.txt
python run_replication.py
```

The two locally provided input files are specified in [data/README.md](data/README.md). They are not distributed here because the underlying market-data redistribution permissions have not been confirmed. The script validates input presence and reports hashes, then regenerates the CSV estimates, 840 monthly coefficient sets (two training starts, five models, 84 months each), evaluation forecasts, non-inferiority grid and four figures. The reported summary tables can be compared with the frozen results in `results/`.

The pre-existing historical simulation and Student-t GARCH forecasts are read from their archived benchmark file. The QR analysis was freshly reproduced. Historical simulation and GARCH recursion were verified against archived inputs, not through a new complete GARCH re-estimation. The earlier pipeline code provides context for those forecasts and for feature construction; full raw-file/calendar re-verification requires access to the original archives.

## Interpretation and limitations

The research is observational. Gross option volumes do not identify buyer-initiated trading, investor beliefs or a causal anchoring effect. The original superiority comparison and post-hoc non-inferiority extension used previously examined periods. Inferential results are exploratory and nominal. The full historical official calendar and complete raw derivatives files were not independently reverified.

## Access

This is a review-stage supplement. Please do not redistribute the study materials or third-party market data without confirmation of the relevant permissions. Reviewers needing authorized access to the archived derived inputs should contact the corresponding author via the conference submission. No data license or permission to redistribute third-party records is asserted.
