"""Single-quarter, initially flat, close-to-close pairs ledger."""
import numpy as np
import pandas as pd


PARTICIPATION = .01
SLIPPAGE = .0005
TRADE_COLUMNS = "pair entry exit net side signal exit_signal status gross cost notional".split()
COUNTS = ("entries exits pending held stale capped_entries blocked_exits "
          "cancelled_entries unfilled_exits").split()


def simulate(levels, turnover, picks, start, end, fee=.0015, borrow=.10, capital=1000000,
             unwind_from=None):
    """Return (daily, trades); monetary fields are fractions of initial capital.

    Supply the complete session calendar in levels, including warmup. Quotes
    require positive PKR turnover. Each positive-beta pair gets 20% gross
    at most. Side +1 buys A and shorts B. Borrow is annual ACT/365.
    The last supplied session in the interval is a scheduled liquidation:
    cancel pending entries, try full exits, mark failed exits with exit=NaT.
    Do not chain a quarter with open exposure as if it ended flat.
    """
    for frame in (levels, turnover):
        idx = frame.index
        if (not isinstance(idx, pd.DatetimeIndex) or not idx.is_unique
                or not idx.is_monotonic_increasing or idx.hasnans
                or not idx.equals(idx.normalize()) or not frame.columns.is_unique):
            raise ValueError("Expected unique columns and sorted unique daily dates")
    first, last = (pd.Timestamp(d, tz=levels.index.tz) for d in (start, end))
    if pd.isna(first) or pd.isna(last) or first > last:
        raise ValueError("Invalid date range")
    if not np.isfinite([fee, borrow, capital]).all() or min(fee, borrow) < 0 or capital <= 0:
        raise ValueError("Invalid costs or capital")
    names = [p[key] for p in picks for key in ("a", "b")]
    if len(picks) > 5 or len(set(names)) != len(names):
        raise ValueError("Expected at most five disjoint pairs")
    dates = levels.index
    sessions = dates[(dates >= first) & (dates <= last)].rename("session")
    history = dates[dates <= last]
    daily = pd.DataFrame(0., index=sessions,
                         columns=["gross", "fees", "slippage", "borrow", "exposure", *COUNTS])
    trades = []
    for pick in picks:
        a, b = pick["a"], pick["b"]
        alpha, beta = float(pick["alpha"]), float(pick["beta"])
        if not np.isfinite([alpha, beta]).all() or beta <= 0:
            raise ValueError("Expected finite coefficients and positive beta")
        prices = levels.loc[history, [a, b]].astype(float)
        volume = turnover[[a, b]].reindex(history).astype(float)
        prices = prices.where(np.isfinite(prices) & (prices > 0)
                              & np.isfinite(volume) & (volume > 0))
        joint = np.log(prices.dropna())
        spread = joint[a] - alpha - beta * joint[b]
        prior = spread.shift().rolling(60)
        sd = prior.std()
        z = (spread - prior.mean()) / sd.where(sd > 1e-12)
        _ledger(daily, trades, f"{a}/{b}", beta, prices.loc[sessions].to_numpy(),
                volume.loc[sessions].to_numpy() * PARTICIPATION / capital,
                z.reindex(sessions).to_numpy(), fee, borrow, unwind_from)

    daily[COUNTS] = daily[COUNTS].astype(int)
    daily["cost"] = daily.fees + daily.slippage + daily.borrow
    daily["net"] = daily.gross - daily.cost
    ledger = pd.DataFrame(trades, columns=TRADE_COLUMNS)
    for col in ("entry", "exit", "signal", "exit_signal"):
        ledger[col] = ledger[col].astype(sessions.dtype)
    ledger = ledger.astype(dict(side=int, net=float, gross=float, cost=float, notional=float))
    return daily, ledger.sort_values("entry", kind="stable", ignore_index=True)


def _ledger(daily, trades, pair, beta, prices, caps, scores, fee, borrow, unwind_from=None):
    weights = np.array([1., -beta]) / (1 + beta)
    units = np.zeros(2)
    prev = np.zeros(2)
    side = 0
    order = None  # desired side, signal date
    for i, date in enumerate(daily.index):
        final = i == len(daily) - 1
        valid = np.isfinite(prices[i])
        live = valid.all()
        mark = np.where(valid, prices[i], prev)
        gross = financing = traded = 0.
        if side:
            gross = units @ (mark - prev)
            days = (date.date() - daily.index[i-1].date()).days
            financing = -np.minimum(units * prev, 0).sum() * borrow * days / 365
            if not live:
                daily.at[date, "stale"] += 1
        closing = final or (unwind_from is not None and date >= unwind_from)
        if closing:
            if side and order is None:
                order = (0, pd.NaT)
            elif not side and order is not None:
                daily.at[date, "cancelled_entries"] += 1
                order = None

        if live and order is not None:
            target, source = order
            if target:
                # Scale both legs together; never shift unused capacity to another pair.
                traded = min(.2, np.min(caps[i] / np.abs(weights)))
                units = target * weights * traded / mark
                side = target
                trade = dict(pair=pair, entry=date, exit=pd.NaT, side=side,
                             signal=source, exit_signal=pd.NaT, status="open_end",
                             gross=0., cost=0., notional=traded)
                trades.append(trade)
                daily.at[date, "entries"] += 1
                daily.at[date, "capped_entries"] += int(traded < .2)
                order = None
            elif (np.abs(units * mark) <= caps[i]).all():
                traded = np.abs(units * mark).sum()
                trade.update(exit=date, status="end" if pd.isna(source) else "exit")
                daily.at[date, "exits"] += 1
                side = 0
                order = None
            else:
                daily.at[date, "blocked_exits"] += 1
                if unwind_from is not None:
                    # Sell the same proportion of both legs; retry the rest.
                    gross_legs = np.abs(units * mark)
                    fraction = np.min(caps[i] / gross_legs)
                    traded = fraction * gross_legs.sum()
                    units *= 1 - fraction

        if side or traded:
            daily.at[date, "gross"] += gross
            daily.at[date, "borrow"] += financing
            daily.at[date, "fees"] += traded * fee
            daily.at[date, "slippage"] += traded * SLIPPAGE
            trade["gross"] += gross
            trade["cost"] += financing + traded * (fee + SLIPPAGE)
            trade["net"] = trade["gross"] - trade["cost"]
        if side:
            daily.at[date, "held"] += 1
            daily.at[date, "exposure"] += np.abs(units * mark).sum()
            if final:
                daily.at[date, "unfilled_exits"] += 1

        # Signals observed at this close cannot execute until a later joint close.
        z = scores[i]
        if not closing and order is None and np.isfinite(z):
            if not side and abs(z) >= 2:
                order = (-1 if z > 0 else 1, date)
            elif side and side * z >= -.25:
                order = (0, date)
                trade["exit_signal"] = date
        if order is not None and not final:
            daily.at[date, "pending"] += 1
        prev = mark
