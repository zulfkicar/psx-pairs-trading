# Sector Relationships and Pairs Trading on the Pakistan Stock Exchange

**Group Project · CS-439 Data Science**

**Members:** Muhammad Zulfiqar Ali, Hamza Hasan Ellahie

## Introduction

Pairs trading seeks to profit from temporary deviations in the price relationship between two stocks. A trader buys the relatively underpriced stock and sells the other short, expecting the price gap to narrow. The central difficulty is that strong correlation between daily returns does not establish that a price gap will reverse. Even when it does reverse, the gain may not cover the cost of holding and closing both positions.

We examined 4,950 possible pairs drawn from 100 liquid stocks on the Pakistan Stock Exchange. We estimated hedge ratios to determine the relative size of each position and tested whether the resulting price spreads tended to return to a stable level. We then compared pairs within and across sectors using five different lengths of price history, accounting for trading costs and limits on the volume that could be traded.

[Read the notebook](study.ipynb) · [Inspect the trading rules](METHODS.md#quarterly-experiment)

## Portfolio returns after costs

In 2024, only **two of ten simulated accounts** made money after fees, slippage and borrowing costs. For pairs in the same sector, using three years of price history returned **+3.65%**. Using one year returned **−23.91%**.

Before each quarter, we screened the same 100 stocks for pairs to trade. Each account started with PKR 1 million and could hold up to five pairs at a time. We kept the trading rules fixed and varied how far back we looked.

| Price history | Same sector | Across sectors |
|---|---:|---:|
| 6 months | −9.38% | −3.67% |
| 12 months | −23.91% | −16.69% |
| 18 months | −19.59% | +1.86% |
| 24 months | −5.44% | −12.27% |
| 36 months | +3.65% | −6.00% |

![Cumulative returns and drawdowns for each account in 2024](walk-forward.png)

All ten accounts traded through the same year. That makes it easy to compare them, but one year tells us little about which window will work next.

## Sector correlation and spread stability

In a separate screen using 2021–22 prices, daily returns were more closely correlated within sectors than across them (median 0.45 versus 0.36). Yet no pair passed the [cointegration test](https://doi.org/10.2307/1913236) after correcting for 4,950 comparisons. A strategy requiring that evidence of a stable price relationship stayed in cash.

We also tried trading the five most correlated eligible pairs in each group, with thresholds chosen in 2023. In 2024, the same-sector basket lost 4.16% after fees. The cross-sector basket gained 0.42%, but doubling fees from 15 to 30 basis points per leg turned that into a 1.27% loss.

[Read the notebook](study.ipynb) · [View the sector correlation maps](sector-correlations.png) · [See execution assumptions](METHODS.md#quarterly-experiment)

## Quick start

From the project directory in a Python 3.13 virtual environment:

```sh
python -m pip install -r requirements.txt
python -B replay.py
```

This runs the notebook on 24 simulated stocks and leaves the saved historical results intact.

## Data

We used daily quotations from Business Recorder (KhiStocks), sector classifications and corporate action notices from the Pakistan Stock Exchange, and PSXData for a cross-check. The raw quotes are not included. See the [historical input format](METHODS.md#data), [run instructions](METHODS.md#run-locally) and [corporate action ledger](actions.csv).
