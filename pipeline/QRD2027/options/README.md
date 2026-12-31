# QRD 2027 · NIFTY OTM volume data

Read data_quality_report.html or the Markdown edition. For direct use, master_with_ovi.csv is the left join, daily_options.csv is the requested 2011–2026 origin grid and source_ledger.csv records one observation per requested daily URL. See tables/format_overlap.json for the additional July overlap ZIP. Raw ZIPs for the main series are a separate download.

## Offline replay

Extract the research and raw packages into the same directory. Keep the QRD2027 folder hierarchy. With Python 3.12, an English date locale and dependencies from requirements.txt, run from QRD2027/options

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sh run.sh
```

The supplied snapshot contains archive/full_audit.csv, archive/full_features.csv and archive/overlap_2024-07-05.zip. The raw package adds archive/raw/YYYY-MM-DD.zip. The replay uses the stored daily audit as its source manifest, reads every ZIP independently, checks its hash, reconstructs features and asserts agreement. It checks the cached overlap ZIP too. No network is needed with both packages. To render the written report with Pandoc run

```sh
pandoc data_quality_report.md -s --embed-resources -c style.css -o data_quality_report.html
```

## New collection, only if permitted

Use a separate working copy to keep the original evidence intact. In a new copy without archive/ or checks/, launch the collector from QRD2027/options

```sh
python collect_options.py --master ../data/processed/master_dataset.csv --output archive --mode full --workers 3
```

The run used three workers, groups of twenty, one second between groups, and no automatic retry after denial. Check the log for HTTP 403 or 429 before any further access. Do not continue on access refusal. The optional overlap script makes one official request if the UDiFF overlap archive is absent and the full run has no access restriction. After collection use sh run.sh. New vendor bytes may change and require review before comparisons. Retain old files and ledgers.

The uploaded pilot is preserved under pilot/. The executing collector added a shared stop flag to block queued network requests on HTTP 403/429. A two-digit-year parsing fix was added to the working copy while the original process was running. The frozen first-pass CSV therefore has 3,959 successes. recover.py applies this parsing correction offline, producing 3,960 successes in daily_options.csv. The original parse failure is retained in source_ledger.csv. checks/ is disposable intermediate output. The primary extraction is corroborated using a separate reader, exponential strike bounds and a difference of logs in check_raw.py. package.py produces the two archives from this directory and checks each ZIP for CRC errors.

## New fields

* date is the forecast origin. next_date and target_pct remain master outcome metadata. target_split follows next_date. paired_ovi is an eligibility mask only. The final row remains available for feature analysis.
* options_status is ok, failed, not_attempted or outside_origin_range. raw_available identifies archived ZIPs including rejected observations. ovi_valid indicates a usable feature within scope. pilot_ovi is a historical cross-check only.
* format, expiry, dte (calendar days), futures_close (index points), futures_volume (contracts), eligible_count and tie describe expiry selection. nifty_close is a copy of the master input. underlying_max_abs_diff compares positive UDiFF underlying quotes to this level. basis_pct is 100 times the futures premium relative to the master close. lot_sizes records distinct UDiFF NewBrdLotQty values on the matching option expiry where present.
* put_volume and call_volume count contracts in the fixed wings. The corresponding listed and active fields count strikes in those wings and those with positive volume. top_share fields give the largest single-strike share of each wing. thin_one and thin_two identify the smaller active-strike count equal to one or at most two. These are flags only.
* pcr is the selected put/call ratio. ovi is its natural logarithm. wing_volume sums the two wings. same_expiry_volume includes all strikes of that expiry. total_option_volume and nifty_option_rows cover NIFTY options across all expiries. expiry_roll and ovi_change compare only immediately adjacent valid sessions.
* tables/raw_reconstruction.csv retains underlying evidence for failed wing tests in the columns suffixed _check. eligible_expiries lists candidates in rank order. Empty cells denote unavailable statistics. The source ledger distinguishes the original run from offline reprocessing and pilot hashes. The earlier NIFTY/VIX source manifest and audit are in ../documentation. No Phase 1 raw data are needed to use the supplied master.
