"""Continuous five-slot account; roll forward unfilled exits."""
import numpy as np
import pandas as pd
from execution import simulate
from windows import choose


def continuous(levels, turnover, family, group):
    dates = levels.loc["2024"].index
    account = pd.DataFrame(0.,index=dates,columns=["gross","cost","net","held","exposure",
                                                 "fees","borrow","slippage","entries","stale"])
    loans, log = [], []
    for cut,rows in family.groupby("start"):
        end = dates[dates.quarter==cut.quarter][-1]
        # Consult only the previous close, not eventual exit dates.
        occupied = [names for names,d in loans if d.loc[d.index<cut,"held"].iloc[-1]]
        reserved = {s for names in occupied for s in names}
        available = rows[~rows.a.isin(reserved)&~rows.b.isin(reserved)]
        picks = choose(available,group)[:5-len(occupied)]
        for pick in picks:
            d,t = simulate(levels,turnover,[pick],str(cut.date()),"2024-12-31",
                           unwind_from=end)
            loans.append(((pick["a"],pick["b"]),d))
            account.loc[d.index] += d[account.columns].to_numpy()
            if not t.empty:
                log.append(t.assign(quarter=cut.quarter))
    assert account.held.max()<=5
    trades = pd.concat(log,ignore_index=True) if log else pd.DataFrame()
    assert np.isclose(account.net.sum(),trades.net.sum() if log else 0.)
    return account,trades

