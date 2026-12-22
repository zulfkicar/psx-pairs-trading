"""Run with python -B -m unittest test_actions from this directory."""
import unittest
from pathlib import Path

import pandas as pd

from actions import COLUMNS, TERMS, UNIVERSE, audit, resets


class Actions(unittest.TestCase):
    def setUp(self):
        self.q = pd.DataFrame(dict(symbol=UNIVERSE, date=pd.Timestamp("2021-01-04"),
                                   close=50., ref=50., volume=1))
        extra = pd.DataFrame([
            ("TRG", "2021-01-05", 12, 11, 0),
            ("TRG", "2021-01-06", 30, 30, 1),
            ("TRG", "2021-01-07", 30, 0, 1),
            ("OTHER", "2021-01-06", 25, 25, 1),
            ("OTHER", "2021-01-07", 10, 10, 1),
        ], columns=self.q.columns)
        extra.date = pd.to_datetime(extra.date)
        self.q = pd.concat([extra,self.q], ignore_index=True)
        self.row = pd.DataFrame([[pd.Timestamp("2021-01-06"), "TRG", "verified",
                                  "test", "cash+rights", 10., .5, 10., 1.5]], columns=COLUMNS)

    def test_gap_and_full_subscription(self):
        self.assertEqual(resets(self.q).prior.tolist(), [50])
        self.assertEqual(len(audit(self.q,self.row)), 1)
        self.row.loc[0,"subscription"] = 0
        with self.assertRaises(ValueError):
            audit(self.q,self.row)

    def test_reject_unsafe_edits(self):
        for bad in (self.row.iloc[:0], pd.concat([self.row]*2),
                    self.row.assign(status="unexplained"), self.row.assign(evidence=" "),
                    self.row.assign(cash=float("nan")), self.row.assign(status="guess")):
            with self.assertRaises(ValueError):
                audit(self.q,bad)

    def test_release(self):
        data = pd.read_csv(Path(__file__).with_name("actions.csv"))
        self.assertEqual(list(data), COLUMNS)
        self.assertEqual(len(set(UNIVERSE)), 100)
        self.assertEqual(data.symbol.nunique(), 80)
        self.assertFalse(set(data.symbol)-set(UNIVERSE))
        self.assertEqual(data.status.value_counts().to_dict(), {"verified":438,"unexplained":2})
        self.assertTrue(data.evidence.str.fullmatch(
            r"PSX [0-9-]+ pp?[0-9/]+( \+ ([0-9-]+ p[0-9]+|offer 226915))?|NRSL consolidation 2021-08-17"
        ).all())
        events = data.set_index(["symbol","date"],verify_integrity=True)
        unknown = events[events.status=="unexplained"]
        self.assertEqual(set(unknown.index), {("NCL","2022-08-04"),("PSMC","2024-01-19")})
        self.assertTrue(unknown[TERMS].isna().all().all())
        for key, terms in [(("MARI","2024-09-16"),[134,0,0,9]),
                           (("NRSL","2021-08-17"),[0,0,0,.5]),
                           (("IMAGE","2024-03-06"),[0,.75,10,1.75]),
                           (("MUGHAL","2021-03-11"),[3,.16,68,1.16])]:
            self.assertEqual(events.loc[key,TERMS].tolist(), terms)


if __name__ == "__main__":
    unittest.main()
