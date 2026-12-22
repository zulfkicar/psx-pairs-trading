import unittest
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint
from windows import screen, choose, MONTHS
from inputs import artificial


class Formation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data, cls.sectors = artificial()
        cls.p = data.pivot(index="date",columns="symbol",values="close").iloc[:,:6]
        cls.p.iloc[::22,2] = np.nan

    def test_lag_one(self):
        for m in MONTHS:
            start = pd.Timestamp("2024-04-01")
            rows = screen(self.p,self.sectors,start,m)
            for r in rows.itertuples():
                sample = self.p.loc[(self.p.index>=start-pd.DateOffset(months=m)) &
                                    (self.p.index<start),[r.a,r.b]].dropna()
                y,x = np.log(sample.values).T
                t,p,_ = coint(y,x,maxlag=1,autolag=None)
                np.testing.assert_allclose([r.t,r.p],[t,p],atol=1e-9)
                beta,alpha = np.polyfit(x,y,1)
                np.testing.assert_allclose([r.beta,r.alpha],[beta,alpha],atol=1e-9)
                e = y-beta*x-alpha
                phi = np.polyfit(e[:-1],e[1:],1)[0]
                if 0 < phi < 1:
                    self.assertAlmostEqual(r.half,np.log(.5)/np.log(phi),places=6)

    def test_future_cannot_change_ranking(self):
        x = self.p.copy()
        x.loc["2024-07":] = np.nan
        for m in MONTHS:
            pd.testing.assert_frame_equal(screen(x,self.sectors,"2024-07-01",m),
                                          screen(self.p,self.sectors,"2024-07-01",m))

    def test_disjoint_slots(self):
        df = pd.DataFrame(dict(a=list("AABCEGIKM"),b=list("BCDFHJ LNO".replace(" ","")),
                               candidate=True,group="Within"))
        picks = choose(df,"Within")
        self.assertEqual(len(picks),5)
        self.assertEqual(len({p[k] for p in picks for k in ("a","b")}),10)
        self.assertEqual(choose(df,"Across"),[])

