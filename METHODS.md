# PSX pairs trading

## Run locally

Use Python 3.13. The default run uses 24 simulated stocks.

```sh
python -m pip install -r requirements.txt
python -B replay.py
```

For the historical study, supply the matching Business Recorder (KhiStocks) quotations. Only the optional reconciliation command needs a second file from PSXData.

```sh
python -B replay.py --panel quotes.csv
python -B reconcile.py quotes.csv comparison.csv
```

Add `--save` to update [study.ipynb](study.ipynb) only with the matching historical rows. The notebook has regression checks for this specific universe and sample.

## Data

CSV or Parquet: date (YYYY-MM-DD), symbol, close, ldcp (session reference), turnover (shares), average (rupees). Dates outside 2021–24 are excluded. Identical duplicates collapse; conflicting duplicates and negative or missing numbers stop the run. The study uses 543,285 rows across 987 dates. Four calendar flags are retained because trades were recorded. Substituting the close for missing traded averages left the original 100 names unchanged.

For comparison supply PSXData columns date, symbol, close, volume. The outer join reports unmatched keys and differences above one paisa without overwriting either source. Of 350,630 shared keys, 47 differed. Both sources reported trading in two of those cases, neither in the study universe.

We chained close / ldcp on traded days with positive prices. This removes reference resets from daily returns, but doesn't model dividend reinvestment, rights subscriptions or forced exits. For an independent check, pass `--terms events.csv` with symbol, date, cash per old share (`cash`), new paid shares per old share (`rights`), subscription price (`subscription`) and total shares after the action per old share (`multiplier`). Expected reference = (prior traded close − cash + rights × subscription) / multiplier. Use verified terms only.

We ranked stocks by median daily turnover in 2021–22 and took sector names from the [30 December 2022 PSX report](https://dps.psx.com.pk/download/closing_rates/2022-12-30.pdf#page=4). We chose thresholds in 2023 and simulated trades in 2024 at the next available joint close. Fees were 15 basis points per leg.

## Quarterly experiment

[Reference ledger](actions.csv) · [Rolling estimates](windows.py) · [Execution](execution.py) · [Continuous account](carry.py)

Run `python -B -m unittest discover` for the numerical and trading fixtures. With the historical input, `python -B actions.py quotes.csv` also checks the complete set of resets against the dated ledger. A verified row means the terms reproduce the reference within one paisa. The two unresolved observations are not cash dividends. The ledger audits the linked series; it does not turn it into a reinvested total-return index.

We held the 2022 universe fixed. Before each 2024 quarter we took the trailing 6, 12, 18, 24 or 36 calendar months and required 90% coverage per stock. Regressions use joint observations, alphabetical orientation, log levels, an intercept and a one-lag residual test. A return after a gap can span several sessions. We report Benjamini–Hochberg counts per screen, not a global guarantee across overlapping periods. Candidate ranks use unadjusted p < .05, positive beta and return correlation ≥ .50.

Each PKR 1 million simulation has five fixed slots. Take the lowest p-values without reusing names. Signals use 60 prior observations, a 2σ entry and 0.25σ exit. Orders wait for the next joint close. We cap fills at 1% of each leg’s session turnover (shares × average, or close when the average is missing). Fill-day turnover constrains execution, not selection. Fees are 15 bp plus 5 bp slippage on each leg, with 10% annual borrow on the marked short over calendar days. These are assumptions, not broker quotes. Units are fractional. No interest on cash, margin calls, locate data or price-limit queues.

The first test requires a full exit and stops linking quarters if a position remains. The continuous account instead sells down both legs in proportion, retains unavailable slots until the next review and carries exposure and financing beyond quarter end. Returns use initial capital. Drawdowns use the running peak including initial capital. Doubling fees holds fills fixed. The July experiments above and quarterly comparisons reuse 2024; neither is fresh validation.

## References

[Engle and Granger on cointegration](https://doi.org/10.2307/1913236) · [Granger on lagged prediction](https://doi.org/10.2307/1912791) · [MacKinnon on test probabilities](https://doi.org/10.1080/07350015.1994.10510005)
