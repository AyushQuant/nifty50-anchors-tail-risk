---
title: "NIFTY options volume imbalance"
subtitle: "QRD 2027 · Data quality and availability audit · 30 December 2026"
---

## Decision

**The fixed indicator is available on 3,960 of 3,963 requested origins (99.92%).** The left join retains all 4,458 original master rows. Of the previous 3,963 realized targets, 3,959 have a usable origin indicator (99.90%). All 989 test targets are covered. No outcome was used in selecting contracts, defining thresholds or calculating OVI. No models were fitted.

The principal quality concerns are a missing feature on a stress date, thinner early strike support, changing contract specifications and reliance on end-of-day publication. OVI measures relative gross traded contract volume. A positive number means more put than call volume in the chosen bands. It cannot identify who initiated trades, investor beliefs, net positions or hedging motives.

## Calendar and availability

The calendar is the existing NIFTY session sequence. The requested origins run from 3 January 2011 to 29 December 2026. Coverage is conditional on that reconciled calendar. The earlier master audit could not exclude dates missing from every source. The source NIFTY/VIX file was preserved, and the exported master columns were checked for exact equality after round-trip CSV parsing.

| Realized target period | Prior targets | Valid OVI | Coverage | Near high covered | Near low covered |
|:--|--:|--:|--:|--:|--:|
| 2011–2019 training | 2,226 | 2,224 | 99.91% | 290 / 290 | 27 / 27 |
| 2020–2022 validation | 748 | 746 | 99.73% | 95 / 95 | 6 / 6 |
| 2023–29 Dec 2026 test | 989 | 989 | 100.00% | 117 / 117 | 4 / 4 |
| All prior targets | 3,963 | 3,959 | 99.90% | 502 / 502 | 37 / 37 |

The two denominators of 3,963 refer to different sets of dates. The first 2011 target uses a 2010 origin outside collection. The final 2026 close yields OVI of −0.1961 but has no in-range subsequent return. December 2019 and December 2022 close dates enter the following split when the target falls in January.

| Origin | Target | Disposition |
|:--|:--|:--|
| 31 Dec 2010 | 3 Jan 2011 | Outside the requested origin interval |
| 9 Oct 2013 | 10 Oct 2013 | HTTP 404 from the official legacy URL |
| 17 Mar 2020 | 18 Mar 2020 | No positive put volume in the selected band |
| 30 Mar 2021 | 31 Mar 2021 | HTTP 404 from the official legacy URL |
| 29 Dec 2026 | — | Valid origin only |

The two HTTP failures establish unavailability at the recorded URLs, not the absence of trading. On 17 March 2020 the March contract had nine days remaining. The next eligible future expired 30 April, 44 days away, and closed at 8,949.85. Seven put strikes were listed in the band and none traded. Four of eight calls traded 806 contracts in total. The master records India VIX of 62.93 and a low breakout. This exclusion may be informative about stress. The raw counts remain in the reconstruction table. No other maturity was substituted and no pseudocount or interpolation was used.

## Construction and timing

1. Select NIFTY index futures and options only. Read legacy FUTIDX and OPTIDX or UDiFF IDF and IDO. Check trade date, actual expiry where populated, instrument uniqueness, positive strikes and nonnegative integer contract volumes.
2. Among positive-volume futures with a positive finite close and 10–50 calendar days remaining, minimize absolute distance to 30 days. Use the earlier expiry for ties. Use the observed futures close F, not the spot index.
3. Within this expiry, sum put contracts for −0.05 ≤ ln(K/F) ≤ −0.01 and call contracts for 0.01 ≤ ln(K/F) ≤ 0.05. Both totals must be positive. OVI equals ln(put contracts / call contracts).
4. Join on the origin date before any sample filtering. Preserve the next master session even when OVI is missing. Changes and roll flags require valid observations on both adjacent sessions. Only calendar labels, master eligibility and next-session dates enter the coverage classification.

The source files contain closing data. The earliest defensible forecast origin is **after the derivatives report and the index and VIX closes have been published**. Historical downloads do not establish original release timestamps or revision histories. Same-close execution cannot be assumed. For operational use, verify dissemination before the next session and retain an as-published snapshot. The master fields for realized returns, target dates and the paired mask must stay out of the predictor set.

## Collection and independent checks

Full mode attempted all 3,963 URLs with three workers, twenty-date chunks and a pause between chunks. A shared stop flag prevents queued requests after a 403 or 429. Neither occurred. The archive contains 3,961 primary ZIPs totaling 2,260,376,770 bytes and one separately identified overlap ZIP. Each primary file with a hash was read from disk and verified against its ledger. Both available and unavailable dates have URL evidence.

The supplied pilot had 75 successful observations under the fixed rule. Its earlier 14–45 screen had 71. The 10–50 protocol was used throughout this audit. The collector's initial pass returned 3,959 valid rows. The 14 May 2012 ZIP used two-digit years in the timestamp and expiry. An offline parsing correction recovered that date, with 347,341 puts and 479,293 calls. The original failure, bytes, digest and correction status remain in the ledger.

A second reader processed 7,897,638 NIFTY option records across the available daily files. It ranked futures independently, calculated strike bounds as F times exponentials, and reconstructed OVI by subtracting log volumes. For all 3,960 valid days, expiry, maturity, futures price and volume, option counts, wing totals, strike counts and OVI agreed within numerical tolerance. Selected wing volume never exceeded same-expiry volume, which never exceeded all-expiry volume. These are internal checks of reported contract counts. They cannot verify actual trades independently of NSE.

**Pilot reconciliation.** All 75 dates reproduced the supplied expiry, wing volumes and OVI. Of those, 71 ZIP hashes matched. On 15 November 2023, 15 February 2024, 15 May 2024 and 5 July 2024 the ZIPs had matching byte counts and different hashes. The original pilot ZIPs were absent, so the cause cannot be determined. Both hashes are preserved. Do not claim identical raw histories.

**Format reconciliation.** A separate official UDiFF download for 5 July 2024 matched all 1,634 legacy NIFTY option keys, closing prices and contract volumes. Maximum volume difference was zero. The overlap JSON's overall pilot-match flag is false because the legacy ZIP hash changed. The contract comparison itself reproduced the pilot. The production series uses the legacy file through 5 July and UDiFF from 8 July. All 615 UDiFF sessions had positive underlying price evidence matching the master exactly. The 3,345 valid legacy days lack that field. A one-day overlap does not establish equivalence on every day.

## Annual quality and structural changes

Thin support below means at most two active strikes on the less populated side. The flag is diagnostic and does not exclude a session.

| Origin year | Valid / requested | Thin | Median smaller active count | Mean OVI | SD |
|:--|--:|--:|--:|--:|--:|
| 2011 | 247 / 247 | 247 | 2 | -0.033 | 0.421 |
| 2012 | 251 / 251 | 251 | 2 | -0.042 | 0.396 |
| 2013 | 249 / 250 | 163 | 2 | -0.023 | 0.402 |
| 2014 | 244 / 244 | 1 | 5 | 0.029 | 0.362 |
| 2015 | 248 / 248 | 0 | 6 | -0.190 | 0.300 |
| 2016 | 247 / 247 | 1 | 6 | -0.108 | 0.308 |
| 2017 | 248 / 248 | 0 | 7 | 0.052 | 0.382 |
| 2018 | 246 / 246 | 0 | 8 | -0.092 | 0.381 |
| 2019 | 245 / 245 | 0 | 8 | -0.142 | 0.375 |
| 2020 | 251 / 252 | 4 | 8 | -0.008 | 0.550 |
| 2021 | 247 / 248 | 0 | 12 | 0.104 | 0.295 |
| 2022 | 248 / 248 | 0 | 13 | -0.025 | 0.307 |
| 2023 | 246 / 246 | 0 | 14 | 0.114 | 0.343 |
| 2024 | 249 / 249 | 0 | 18 | -0.035 | 0.298 |
| 2025 | 249 / 249 | 0 | 19 | -0.156 | 0.286 |
| 2026 | 245 / 245 | 0 | 19 | -0.226 | 0.299 |

![Daily coverage, raw OVI and strike support. The vertical guide marks the production format change.](figures/coverage_and_support.png)

**Maturity and rolls.** Valid dates had 12–47 days remaining, median 29. There was one candidate on 2,615 dates and two on 1,345 dates. The earlier date won all 99 ties. All 192 changes in selected expiry among adjacent valid sessions moved forward. Mean absolute OVI change was 0.385 on rolls versus 0.317 on 3,764 unchanged-expiry transitions. This descriptive difference motivates retaining maturity and roll information in future work. It does not justify changing the protocol.

**Support and concentration.** Twelve dates had a single active strike on one wing. In total 667 dates had at most two, with 661 of those in 2011–2013. OVI standard deviation was 0.423 for the thin group and 0.364 otherwise. The median larger of the two leading-strike shares fell from 61.5% in 2011 to 33.4% in 2026. Holding log widths fixed does not hold the number of contracts or strikes fixed.

**Contract structure.** The UDiFF board lot quantity on the selected expiry went from 25 to 75 at the 15 January 2025 origin and to 65 at the 15 December 2025 origin. These are dates in this selection rule, not regulatory effective dates. A common lot multiplier cancels in the same-expiry ratio, while direct cross-period comparisons of volume levels can be misleading. All selected 2024 expiries were Thursdays. In 2025, 156 selections were Thursdays and 93 Tuesdays. In 2026, 191 were Tuesdays and 54 Mondays. Calendar days to the reported expiry were used throughout. Format and market changes coincide with different volatility regimes, so the audit cannot attribute shifts to one cause.

**Extremes.** OVI peaked at 3.054 on 23 March 2020 (17,060 puts and 805 calls) and reached −5.064 on 16 April 2020 (45 puts and 7,122 calls). Both pass the fixed positive-volume rule. They remain untrimmed. The review table flags very thin wings, absolute OVI above three, absolute futures premium above 3% and available underlying discrepancies over 0.01 point. These are review aids only.

## Descriptive relationships

The 3,960 valid origins include the final unpaired session. OVI averaged −0.0487 with standard deviation 0.3746 and median −0.0543. The fifth and 95th percentiles were −0.6214 and 0.5349. OVI was positive on 44.92% of origins. Sample skewness was −0.320 and excess kurtosis 9.72. The extreme March and April 2020 imbalances make tail summaries important.

| Prior 252-session state | Origins | Mean OVI | Median OVI | SD |
|:--|--:|--:|--:|--:|
| Near high | 502 | 0.0880 | 0.0927 | 0.3257 |
| High breakout | 363 | 0.2048 | 0.2256 | 0.3315 |
| Interior | 3,026 | −0.1019 | −0.1042 | 0.3617 |
| Near low | 37 | −0.2045 | −0.2031 | 0.2325 |
| Low breakout | 32 | 0.1455 | 0.0619 | 0.8341 |

The signed high distance is ln(current close / prior high). Near high comprises [−0.01, 0], excluding breakouts. Mean OVI was 0.0880 near the high and −0.0685 across all other dates, a raw difference of 0.1565 log units. Pearson correlations were 0.139 with near-high status, 0.163 with signed high distance and −0.040 with near-low status. The low group is particularly sparse. The test period includes only four near-low dates.

![OVI and contemporaneous market conditions. The box plots hide outlying markers only.](figures/ovi_relationships.png)

The pooled India VIX correlation was −0.018 (Spearman −0.111). Pearson correlations were −0.080 in training, +0.037 in validation and −0.265 in testing. A small pooled linear correlation does not establish independence. Reference states, volatility, maturity, strike support and market structure vary together. These comparisons describe concurrent observations. They do not estimate incremental predictive information, trader intent or a causal effect.

## Replication record

The research package includes the original pilot, frozen master, working collector, recovery and verification scripts, first-pass output, URL and checksum ledger, two figure sets in PDF and PNG and machine-readable tables. The separate raw package contains dated official daily ZIPs. The overlap ZIP and its URL and checksum are in the research package. See README.md for the field guide and replay procedure. The original sample and its later test period have already been examined. Any subsequent forecasting exercise involving OVI should acknowledge that research history.
