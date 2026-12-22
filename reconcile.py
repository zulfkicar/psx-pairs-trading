"""Audit price resets and independent close differences. No source edits."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from inputs import historical


def reconcile(primary, other):
    keys = ['symbol','date']
    x = primary.sort_values(keys).copy()
    other = other.copy()
    other['date'] = pd.to_datetime(other.date, errors='raise')
    other.symbol = other.symbol.astype('string').str.strip().str.upper()
    other = other.loc[other.date.between('2021','2024-12-31')]
    if other[keys].isna().any().any() or not np.isfinite(other[['close','volume']]).all().all():
        raise ValueError("Incomplete secondary quote")
    active = x.volume.gt(0) & x.close.gt(0)
    x['prior'] = x.close.where(active).groupby(x.symbol).transform(lambda s:s.ffill().shift())
    x['reset'] = active & x.ref.gt(0) & (x.prior-x.ref).abs().gt(.005)
    x['basis_factor'] = (x.prior/x.ref.where(x.ref.gt(0))).where(active)
    y = x.merge(other[keys+['close','volume']],on=keys,how='outer',validate='1:1',
                suffixes=('','_other'),indicator=True)
    y['difference'] = (y.close-y.close_other).abs().gt(.010001)
    y['both_traded'] = y.volume.gt(0)&y.volume_other.gt(0)
    return y


def check_terms(panel, terms):
    # multiplier includes new bonus and subscribed shares per old share.
    x = panel.merge(terms,on=['symbol','date'],how='right',validate='1:1')
    fields = ['cash','rights','subscription','multiplier']
    if not np.isfinite(x[fields]).all().all() or (x[fields]<0).any().any() or (x.multiplier<=0).any():
        raise ValueError("Invalid entitlement")
    x['expected_ref'] = (x.prior-x.cash+x.rights*x.subscription)/x.multiplier
    x['matched'] = x.expected_ref.gt(0)&(x.expected_ref-x.ref).abs().le(.010001)
    return x


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('primary')
    parser.add_argument('secondary',type=Path)
    parser.add_argument('--terms')
    args = parser.parse_args()
    read = pd.read_csv if args.secondary.suffix.lower()=='.csv' else pd.read_parquet
    panel = reconcile(historical(args.primary),read(args.secondary))
    print(panel._merge.value_counts())
    print('Reference resets:',panel.reset.eq(True).sum())
    print('Close differences > one paisa:',panel.difference.sum(),
          'both traded:',(panel.difference & panel.both_traded).sum())
    print(panel.loc[panel.difference & panel.both_traded,
                    ['date','symbol','close','close_other']].to_string(index=False))
    if args.terms:
        checked = check_terms(panel,pd.read_csv(args.terms,parse_dates=['date']))
        print('Terms matched:',checked.matched.sum(),'of',len(checked))
        if not checked.matched.all():
            raise SystemExit("Unreconciled terms; do not apply automatically")
