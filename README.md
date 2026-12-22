# Pairs trading on the Pakistan Stock Exchange

**Group Project · CS-439 Data Science**

**Members:** Muhammad Zulfiqar Ali, Hamza Hasan Ellahie

Imagine two cement companies whose shares tend to rise and fall together. One suddenly pulls ahead. Is the other likely to catch up, or has something changed for good?

A pairs trader might buy the lagging stock and sell borrowed shares of the leader, hoping to profit as the gap narrows. The difficult part is deciding what counts as a normal gap. Two stocks can move in the same direction most days and still drift apart for months. Meanwhile, the trader pays to borrow shares and to enter and exit both positions.

We studied **4,950 possible pairs from 100 liquid stocks** on the Pakistan Stock Exchange. We estimated how much of one stock would offset a move in the other, then tested whether the remaining gap tended to return to its usual level. We compared pairs from the same sector with pairs from different sectors and varied the amount of history used to select them.

[Read the notebook](study.ipynb) · [Inspect the trading rules](METHODS.md#quarterly-experiment)

## Could the strategy cover its costs?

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

## Did similar stocks make better pairs?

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
