# Sector Relationships and Pairs Trading on the Pakistan Stock Exchange

**Group Project · CS-439 Data Science**

**Members:** Muhammad Zulfiqar Ali, Hamza Hasan Ellahie

Two stocks can move together for years and then drift apart. In pairs trading, we buy the stock that looks cheaper relative to its partner and short the other. We tested whether the gap closed often enough to cover trading and borrowing costs on the Pakistan Stock Exchange.

We ranked stocks by daily trading value and kept 100 ordinary shares. That gave us **4,950 possible pairs**. We measured how closely their daily returns moved together. We also used a cointegration test to check whether the spread between their log prices tended to return to a stable level.

## From prices to trades

We estimated a hedge ratio for each pair to decide how much of each stock to hold. We then compared the gap, or spread, with its average over the previous 60 observations. When it moved two standard deviations away, we placed an order for the next close when both shares traded.

![GHNI and GHNL: the 14 February signal led to a trade on 15 February. A 29 April signal closed it on 30 April at a 3.42% loss.](trade.svg)

This [fixed-pair example](study.ipynb) shows why a return to the average spread didn’t guarantee a profit. The loss on the short position exceeded the gain on the long position even before fees. As in [Gatev et al.](https://academic.oup.com/rfs/article/19/3/797/1646694), we kept the period used to select pairs separate from the trading period.

## Quarterly portfolios

Before each quarter of 2024, we repeated the search using six months to three years of price history. We simulated a PKR 1 million account for each combination of sector group and history length. Each could hold up to five pairs. We limited trade sizes to 1% of daily trading value and included fees, slippage and borrowing costs.

## Results

Only **two of ten simulated portfolios** made money. For stocks in the same sector, using three years of prices returned **3.65%**, while using one year lost **23.91%**.

| Price history | Same sector | Across sectors |
|---|---:|---:|
| 6 months | −9.38% | −3.67% |
| 12 months | −23.91% | −16.69% |
| 18 months | −19.59% | +1.86% |
| 24 months | −5.44% | −12.27% |
| 36 months | +3.65% | −6.00% |

![Returns and losses from previous peaks for each portfolio in 2024](walk-forward.png)

## What the sector comparison showed

In a separate screen using 2021–22 data, median daily correlation was 0.45 within sectors and 0.36 across sectors. No pair passed the cointegration test after we corrected for all 4,950 comparisons. A strategy that required this stronger evidence stayed in cash. The quarterly experiment above used the less restrictive, unadjusted test.

The notebook uses historical prices through December 2024. The raw quotes aren’t bundled, so the local example uses 24 simulated stocks.

[Notebook](study.ipynb) · [Trading rules](METHODS.md#quarterly-experiment) · [Data](METHODS.md#data) · [Run a simulated example](METHODS.md#run-locally) · [Sector correlations](sector-correlations.png)
