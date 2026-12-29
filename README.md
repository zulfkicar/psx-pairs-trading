# Sector Relationships and Pairs Trading on the Pakistan Stock Exchange

**Group Project · CS-439 Data Science**

**Members:** Muhammad Zulfiqar Ali, Hamza Hasan Ellahie

Two cement companies may move together on most trading days. If one share suddenly becomes more expensive relative to the other, a pairs trader can buy the cheaper share and short the more expensive one. The trade depends on the gap narrowing enough to cover both positions and the cost of trading.

We studied whether shares from the same sector made better trading pairs than shares from different sectors on the Pakistan Stock Exchange. We also varied how much price history we used to choose the pairs. **Only two of our ten simulated portfolios finished 2024 with a profit.** Each used a different sector rule.

[Open the notebook](study.ipynb) · [Sector correlations](sector-correlations.png) · [Data and price adjustments](METHODS.md#data)

## Selecting pairs

We kept 100 actively traded shares, giving us 4,950 possible pairs. We used daily closing prices and the exchange’s reference price to keep changes in the reference price from appearing as ordinary market returns. We checked the quotations against a second source and kept an [adjustment ledger](actions.csv).

In 2021–22, the median correlation between daily returns was **0.45 within sectors** and **0.36 across sectors**. But two stocks can move in the same direction while their prices drift further apart. We used an [Engle–Granger cointegration test](https://doi.org/10.2307/1913236) to check whether the gap between their log prices tended to return to a stable level.

None of the 4,950 pairs passed after correcting for the number of tests. The strategy using this stricter rule stayed in cash. For the quarterly comparison below we also tested a less restrictive rule, using unadjusted p-values below 0.05, a positive hedge ratio and a return correlation of at least 0.50.

## From a spread to a trade

We estimated a hedge ratio for each pair and calculated the spread as the difference between the first log price and the second multiplied by that ratio. To compare spreads on different scales, we expressed each one as a z-score using its previous 60 observations.

We entered when the spread moved two standard deviations from its mean and closed the position when it came back within 0.25 standard deviations. Orders waited for the next close at which both stocks traded.

![GHNI and GHNL: the 14 February signal led to a trade on 15 February. A 29 April signal closed it on 30 April at a 3.42% loss.](trade.svg)

This [fixed-pair example](study.ipynb) shows why a return to the average spread didn’t guarantee a profit. The loss on the short position exceeded the gain on the long position even before fees. As in [Gatev et al.](https://academic.oup.com/rfs/article/19/3/797/1646694), we kept the period used to select pairs separate from the trading period.

## Testing the sector rule in 2024

Before each quarter we selected up to five pairs using only earlier observations. We repeated this for five lengths of price history, once within sectors and once across sectors. Each simulated account started with PKR 1 million. We included fees, slippage and borrowing costs and capped each order at 1% of the stock’s traded value that day.

| Price history | Same sector | Across sectors |
|---|---:|---:|
| 6 months | −9.38% | −3.67% |
| 12 months | −23.91% | −16.69% |
| 18 months | −19.59% | +1.86% |
| 24 months | −5.44% | −12.27% |
| 36 months | +3.65% | −6.00% |

![Returns and losses from previous peaks for each portfolio in 2024](walk-forward.png)

With three years of history, the same-sector portfolio returned **3.65%**. With one year it lost **23.91%**. The cross-sector portfolio did better at three of the five window lengths. We found higher correlations within sectors, but that did not give us a consistent trading advantage.

[Quarterly trading rules](METHODS.md#quarterly-experiment) · [Run the simulated example](METHODS.md#run-locally)

The notebook shows historical results through December 2024. Without the historical price files the example runs on 24 simulated stocks.
