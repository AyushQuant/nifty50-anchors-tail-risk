# Psychological Anchors and Financial Tail Risk
## Phase 1 data audit · QRD 2027 · IIT Bombay

**Decision.** The reconciled sample supports descriptive work and investigation of a pooled specification. It provides little support for fitting a separate 5% conditional quantile near the 252-session low. The high state is more promising for a small specification, with limited tail support for multivariate estimation or backtesting. No model has been estimated. The audit does not establish incremental predictive power.

### Sample and exclusions

The requested period runs from 1 January 2009 through 29 December 2026 inclusive. The master retains 4,458 unique NIFTY 50 sessions, 4,457 India VIX closes from 2 January 2009, 4,457 daily returns and 4,457 outcomes. The opening row has neither VIX nor a lagged NIFTY close. The last row has no in-range outcome. No pre-sample observations, interpolation, forward fills or synthetic prices were used.

|Prior sessions|First complete origin|Last origin|Last outcome date|Complete pairs|Pooled next-return 5th percentile|
|---:|---|---|---|---:|---:|
|200|2009-10-29|2026-12-28|2026-12-29|4,257|−1.5640%|
|252|2010-01-15|2026-12-28|2026-12-29|4,205|−1.5666%|
|300|2010-03-29|2026-12-28|2026-12-29|4,157|−1.5616%|

Each mask removes the first W origins and the last origin. VIX missingness costs no further complete rows. For matched comparisons across windows, use the 300-session mask. The full descriptive table uses each column's available history. The 252 table and correlation matrix restrict origins to that window's complete pairs. Longer lookbacks use pairwise available observations in the matrix.

### Evidence and source selection

The snapshot was assembled on 30 December 2026 by the workspace clock. [The source ledger](sources.csv) lists each saved file, its actual request URL and SHA-256 digest. NSE index CSVs are archived as received. Files ending in .pr retain the first 18 lines of the Pr CSV in each NSE market report ZIP, including the NIFTY row. Yahoo chart JSON and Upstox historical candle JSON (.txt) retain source responses. The symbols ^NSEI and ^INDIAVIX refer to closing levels, with Yahoo prices rounded to two decimals to remove binary representation noise. NSE precision is retained. All dates use India local time.

|Selected close|NSE|Yahoo Finance|Upstox|Missing|
|---|---:|---:|---:|---:|
|NIFTY 50|1,090|3,341|27|0|
|India VIX|557|3,856|44|1|

NSE comes first on each date. NSE history API probes ended in HTTP 503, some archive dates returned 404 and later archive requests returned 403. Collection from that archive stopped. Yahoo initially returned 429, then delivered daily histories with explicit start and end timestamps. Yahoo alone lacked 45 NIFTY and 46 VIX closes on the reconciled calendar. Upstox provided a separate full NIFTY calendar and same-date gap coverage. Prices from other securities were never substituted.

NSE observations are intermittent from 31 May 2011 to 1 September 2016 for NIFTY and 14 May 2014 to 1 September 2016 for VIX. Every one of 1,072 overlapping Yahoo NIFTY closes matched NSE. Across 556 overlapping VIX observations the largest absolute difference was 0.01 point. The official comparison tables contain every overlap and official-only date. A separate [NSE closing report for 29 December 2026](https://nsearchives.nseindia.com/content/indices/ind_close_all_29122026.csv) showed a NIFTY close of 25,274.85, matching both vendors. That spot check is outside the cached official counts. The last VIX close is 13.10 in both vendors.

### Session integrity

The union of valid NIFTY dates matches all 4,458 unique Upstox NIFTY dates exactly, including 21 weekend sessions. Every date has additional evidence from NSE, Yahoo NIFTY or VIX, SENSEX or Upstox Nifty Bank. No additional positive-volume session appeared in Yahoo SBI, Infosys or Reliance. Six Yahoo date placeholders lacked both index closes and any positive volume in the three equities. They appear in reconciliation.csv and were omitted. The absent weekdays file lists candidate closures, without assigning holiday names. NSE market reports with prior closes agreed with the previous retained close within 0.011 point.

The pipeline asserts each next date against the following Upstox NIFTY session and independently recomputes every target from adjacent log levels. No known trading date is skipped. The checks cannot rule out a date missing across all sources, particularly where both indices come from the same vendor. A full official historical trading calendar was unavailable. Before submission obtain an NSE or licensed historical extract covering special sessions and both indices, compare all dates and rerun the audit in a separate snapshot.

### Duplicates, candles and unresolved conflicts

* Two NSE records for 28 August 2012 have identical NIFTY OHLC. One is retained. Conflicting duplicate Upstox VIX rows on 29 June, 2 July and 10 August 2015 were discarded in pairs. The selected master has no duplicate dates.
* Yahoo supplied 30 incomplete NIFTY and 31 incomplete VIX rows. Missing, nonpositive or inconsistent OHLC records are ineligible. The Upstox VIX close on 22 August 2013 fell below its low and was excluded. Six Yahoo and two Upstox flat VIX bars are flagged. A flat range alone does not invalidate an index close. Index volume was not required. Historical OHLC checks cannot certify vendor finalization times or exclude later revisions.
* Source ranges exceed 0.02 point on 60 NIFTY dates and 297 VIX dates. The largest NIFTY difference was 81.95 points on 10 August 2015. NSE and Yahoo agreed on 8,525.60. The largest VIX difference was 17.16 points on 17 June 2009, with Yahoo at 62.05 and Upstox at 44.89. The hierarchy determines selection, never an average. Of the VIX differences, 180 occurred in 2009 and 115 in 2010. **109 flagged dates enter the 252 sample.** Verify early VIX against official history and report a sensitivity sample beginning in 2011. The two later flags also merit review.
* Large moves are retained. The screen flags absolute log returns of at least 5% or absolute VIX simple changes of at least 30%. It identifies 24 dates. No outlier trimming was applied.

### Timing and descriptive results

At the close of t, daily returns equal 100 ln(P_t/P_{t−1}). Historical volatility is the unannualized sample standard deviation of 20 daily percentage returns. VIX is an annualized index quote. Momentum sums 20 or 60 log returns through t. Each prior maximum and minimum uses closes t−W through t−1. The signed distance is ln(current/reference) for both anchors. High proximity covers [−0.01,0] and low proximity [0,0.01]. Positive high distances and negative low distances are strict breakouts. A tie is near. All rolling price calculations precede VIX attachment. Forecasts would be issued after both closes are public. Target, next date, selection masks and source metadata are excluded from predictors.

Across 4,457 returns the mean is 0.0476% and daily SD is 1.1221%. The range is −13.9038% to 16.3343%. Bias-corrected excess kurtosis is 19.577 (Pearson 22.577). Extreme observations materially affect distributional summaries.

|252 state|Origins|Share|Consecutive runs|0.05 × n|Next return ≤ pooled 5th percentile|≤ pooled 1st percentile|
|---|---:|---:|---:|---:|---:|---:|
|Near high|550|13.08%|274|27.50|7|0|
|High breakout|393|9.35%|168|19.65|5|2|
|Near low|37|0.88%|27|1.85|4|1|
|Low breakout|33|0.78%|19|1.65|7|2|
|Interior|3,192|75.91%|174|159.60|188|37|

A run is a consecutive sequence in the same state. Runs can also be dependent. The nominal column approximates the number of observations informing a state's own lower 5% tail. The observed counts use common full-sample thresholds within each window, for description only. They are not VaR violations. A later rolling forecast study must use training information only.

At the low, a state-specific empirical 5th percentile relies on roughly two observations. Near-low counts remain small at 43 and 24 for the 200- and 300-session definitions. At the high, 550 observations allow exploratory tail summaries, but only seven outcomes breach the pooled 5th percentile. Splitting into training and test periods reduces support further. Consider pooled estimation with continuous distances and limited prespecified state effects. Preserve separate breakout labels and use dependence-aware uncertainty estimates. This is a support assessment, not a formal power calculation.
