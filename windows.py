"""Quarterly formation screens. No price after the cut is used to rank pairs."""
from itertools import combinations
import numpy as np
import pandas as pd
from statsmodels.tsa.adfvalues import mackinnonp
from statsmodels.stats.multitest import multipletests

MONTHS = (6, 12, 18, 24, 36)
STARTS = pd.date_range("2024-01-01", periods=4, freq="QS")


def _dot(a,b):
    return np.einsum("ij,ij->i",a,b)


def _center(x):
    return x-x.mean(axis=1,keepdims=True)


def _slope(y,x):
    x = _center(x)
    return _dot(_center(y),x)/_dot(x,x)


def diagnostics(y,x):
    """Rows are complete pair histories in logs. One lag, intercept in stage one."""
    beta = _slope(y,x)
    alpha = y.mean(axis=1)-beta*x.mean(axis=1)
    e = y-alpha[:,None]-beta[:,None]*x
    d = np.diff(e,axis=1)
    # Frisch–Waugh residualisation of the lagged difference (no intercept).
    lag = d[:,:-1]
    def partial(a):
        return a-(_dot(a,lag)/_dot(lag,lag))[:,None]*lag
    r,s = partial(e[:,1:-1]),partial(d[:,1:])
    coef = _dot(r,s)/_dot(r,r)
    err = s-coef[:,None]*r
    t = coef*np.sqrt((r.shape[1]-2)*_dot(r,r)/_dot(err,err))
    phi = _slope(e[:,1:],e[:,:-1])
    half = np.full(len(phi),np.nan)
    valid = (phi>0)&(phi<1)
    half[valid] = -np.log(2)/np.log(phi[valid])
    split = x.shape[1]//2
    early = _slope(y[:,:split],x[:,:split])
    late = _slope(y[:,split:],x[:,split:])
    u,v = _center(np.diff(y,axis=1)),_center(np.diff(x,axis=1))
    return pd.DataFrame(dict(alpha=alpha,beta=beta,early=early,late=late,
        drift=np.abs(early-late),half=half,t=t,rho=_dot(u,v)/np.sqrt(_dot(u,u)*_dot(v,v))))


def screen(prices,sectors,start,months):
    start = pd.Timestamp(start)
    h = prices.loc[(prices.index>=start-pd.DateOffset(months=months)) & (prices.index<start)]
    names = sorted(h.columns[h.count()>=.9*len(h)])
    if not len(h) or len(names)<2 or not h.index.is_monotonic_increasing or not h.index.is_unique:
        raise ValueError("Incomplete or unordered history")
    m = np.log(h[names].to_numpy(dtype=float)).T
    # Batch by joint history length so holidays and suspensions aren't imputed.
    ij = np.array(list(combinations(range(len(names)),2)))
    full = np.isfinite(m)
    counts = (full[ij[:,0]] & full[ij[:,1]]).sum(axis=1)
    chunks = []
    for n in np.unique(counts):
        ids = ij[counts==n]
        for chunk in np.array_split(ids, (len(ids)+255)//256):
            i,j = chunk.T
            mask = full[i]&full[j]
            y,x = [m[k][mask].reshape(len(i),n) for k in (i,j)]
            rows = diagnostics(y,x)
            rows["a"],rows["b"] = np.array(names)[i],np.array(names)[j]
            rows["n"] = n
            chunks.append(rows)
    out = pd.concat(chunks,ignore_index=True)
    if not np.isfinite(out[["rho","t","beta","drift"]]).all().all():
        raise ValueError("Degenerate regression")
    out["p"] = [mackinnonp(t,regression="c",N=2) for t in out.t]
    out["q"] = multipletests(out.p,method="fdr_bh")[1]
    out["sector"] = out.a.map(sectors).where(out.a.map(sectors)==out.b.map(sectors),"Across")
    out["group"] = np.where(out.sector=="Across","Across","Within")
    out["pair"] = out.a+"/"+out.b
    out["candidate"] = (out.rho>=.5)&(out.beta>0)&(out.p<.05)
    out["start"],out["months"] = start,months
    return out.sort_values(["p","pair"]).reset_index(drop=True)


def choose(rows,group):
    """Ranks fixed before the quarter. No name can occupy two slots."""
    pool = rows[rows.candidate & rows.group.eq(group)]
    picked,used = [],set()
    for row in pool.to_dict("records"):
        if used.isdisjoint([row["a"],row["b"]]):
            picked.append(row)
            used.update([row["a"],row["b"]])
            if len(picked)==5:
                break
    return picked


def quarterly(levels,sector):
    return pd.concat([screen(levels,sector,start,m) for start in STARTS for m in MONTHS],
                     ignore_index=True)

