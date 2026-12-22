"""Synthetic fixtures only. Run with python -B -m unittest test_execution."""
import unittest

import numpy as np
import pandas as pd

from execution import simulate


PICK = dict(a="A", b="B", alpha=0, beta=1)


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.days = pd.bdate_range("2024-01-04", periods=6)
        idx = pd.bdate_range(end="2024-01-03", periods=60).append(self.days)
        self.p = pd.DataFrame(100., index=idx, columns=["A", "B"])
        self.p["A"] = 100 * np.exp(np.r_[np.tile([-.01, .01], 30),
                                           -.04, -.03, 0., .01, 0., 0.])
        self.v = self.p * 0 + 1e8

    def sim(self, **kwargs):
        return simulate(self.p, self.v, kwargs.pop("picks", [PICK]),
                        "2024-01-04", kwargs.pop("end", "2024-01-11"), **kwargs)

    def test_partial_exit_retries_and_prevents_new_orders(self):
        self.v.loc[self.days[2],"B"] = 4e6
        d,t = self.sim(unwind_from=self.days[2])
        self.assertEqual(len(t),1)
        self.assertEqual(t.exit.iloc[0],self.days[3])
        self.assertAlmostEqual(d.exposure.iloc[2],.6*.1*(np.exp(.03)+1))
        self.assertEqual(d.held.iloc[2],1)
        self.assertEqual(d.held.iloc[-1],0)
        self.assertAlmostEqual(d.net.sum(),t.net.sum())

    def test_weekend_round_trip(self):
        d, t = self.sim()
        x = t.iloc[0]
        self.assertEqual(len(t), 1)
        self.assertEqual((x.signal, x.entry, x.exit_signal, x.exit), tuple(self.days[:4]))
        self.assertEqual((x.side, x.status), (1, "exit"))
        gain = .1 * np.expm1(.04)
        traded = .4 + gain
        self.assertAlmostEqual(d.gross.iloc[2], .1 * np.expm1(.03))
        self.assertAlmostEqual(d.gross.sum(), gain)
        self.assertAlmostEqual(d.fees.sum(), traded * .0015)
        self.assertAlmostEqual(d.slippage.sum(), traded * .0005)
        np.testing.assert_allclose(d.borrow, np.array([0, 0, 3, 1, 0, 0]) * .01 / 365)
        self.assertAlmostEqual(x.net, gain - traded * .002 - .04 / 365)
        self.assertAlmostEqual(x.net, d.net.sum())

    def test_prior_only_boundary_and_warmup(self):
        # Prior sample z = 2.013; including this observation drops it below 2.
        self.p.loc[self.days, "A"] = 100 * np.exp(.0203)
        self.assertEqual(self.sim()[1].side.tolist(), [-1])
        self.p.iloc[0, 0] = np.nan
        self.assertTrue(self.sim()[1].empty)
        self.p.iloc[:60, 0] = 100.
        d, t = self.sim()
        self.assertEqual(d.pending.iloc[0], 0)
        self.assertEqual(t.entry.iloc[0], self.days[2])

    def test_repeated_trades_reconcile(self):
        self.p.loc[self.days, "A"] = [95., 100., 105., 104., 99., 100.]
        d, t = self.sim(fee=0, borrow=0)
        self.assertEqual(t.side.tolist(), [1, -1])
        self.assertEqual(t.entry.tolist(), list(self.days[[1, 3]]))
        self.assertEqual(t.exit.tolist(), list(self.days[[2, 5]]))
        np.testing.assert_allclose(d.cost, d.slippage)
        for col in ("net", "gross", "cost"):
            self.assertAlmostEqual(t[col].sum(), d[col].sum())

    def test_joint_wait_and_gap_marks(self):
        self.v.loc[self.days[1], "B"] = 0
        self.p.loc[self.days[3], "A"] = np.nan
        self.p.loc[self.days[3:], "B"] = [110., 120., 120.]
        d, t = self.sim()
        self.assertEqual(t.entry.iloc[0], self.days[2])
        self.assertEqual(t.exit.iloc[0], self.days[4])
        self.assertEqual(d.stale.sum(), 1)
        np.testing.assert_allclose(d.gross, [0, 0, 0, -.01, -.01, 0], atol=1e-14)
        self.assertAlmostEqual(d.borrow.iloc[4], .11 * .1 / 365)

    def test_capacity_and_exit_retry(self):
        self.v.loc[self.days[1], "B"] = 2e6
        self.v.loc[self.days[3], "A"] = 1e6
        d, t = self.sim()
        self.assertAlmostEqual(t.notional.iloc[0], .04)
        self.assertEqual(d.capped_entries.sum(), 1)
        self.assertEqual(d.blocked_exits.sum(), 1)
        self.assertEqual(t.exit.iloc[0], self.days[4])
        self.assertAlmostEqual(self.sim(capital=2e6)[1].notional.iloc[0], .02)

    def test_end_states(self):
        d, t = self.sim(end="2024-01-05")
        self.assertTrue(t.empty)
        self.assertEqual(d.cancelled_entries.sum(), 1)
        d, t = self.sim(end="2024-01-08")
        self.assertEqual(t.status.iloc[0], "end")
        self.assertEqual(d.exposure.iloc[-1], 0)
        for volume in [0., 1.]:
            self.v.loc[self.days[2], "A"] = volume
            d, t = self.sim(end="2024-01-08")
            self.assertEqual(t.status.iloc[0], "open_end")
            self.assertTrue(pd.isna(t.exit.iloc[0]))
            self.assertEqual(d.unfilled_exits.sum(), 1)
            self.assertGreater(d.exposure.iloc[-1], 0)
            self.assertEqual(d.fees.iloc[-1], 0)
            self.assertAlmostEqual(d.net.sum(), t.net.sum())

    def test_beta_short_and_overshoot(self):
        self.p.loc[self.days[:3], "A"] = [105., 104., 96.]
        d, t = self.sim(picks=[dict(PICK, beta=3)])
        self.assertEqual(t.side.iloc[0], -1)
        self.assertEqual(t.exit_signal.iloc[0], self.days[2])
        self.assertAlmostEqual(d.borrow.iloc[2], .05 * .10 * 3 / 365)
        self.assertAlmostEqual(d.gross.iloc[2], .05 * 8 / 104)

    def test_five_slots_and_idle(self):
        idle, empty = self.sim(picks=[])
        self.assertTrue(empty.empty)
        self.assertFalse(idle.to_numpy().any())
        one, _ = self.sim()
        picks = [PICK]
        for i in range(4):
            a, b = f"A{i}", f"B{i}"
            for frame in (self.p, self.v):
                frame[[a, b]] = frame[["A", "B"]]
            picks.append(dict(PICK, a=a, b=b))
        d, t = self.sim(picks=picks)
        np.testing.assert_allclose(d.net, one.net * 5)
        self.assertAlmostEqual(d.exposure.iloc[1], 1)
        self.assertAlmostEqual(t.net.sum(), d.net.sum())
        with self.assertRaises(ValueError):
            self.sim(picks=picks + [dict(PICK, a="X", b="Y")])

    def test_future_perturbation(self):
        d, _ = self.sim()
        self.p.iloc[-3:] *= 2
        self.v.iloc[-3:] = np.nan
        changed, t = self.sim()
        pd.testing.assert_frame_equal(d.iloc[:-3], changed.iloc[:-3])
        self.assertTrue(pd.isna(t.exit.iloc[0]))
        self.assertAlmostEqual(changed.net.sum(), t.net.sum())

    def test_invalid_inputs_and_empty_interval(self):
        for args in [dict(picks=[PICK, PICK]), dict(capital=0), dict(fee=-1),
                     dict(picks=[dict(PICK, beta=0)]), dict(end="2022")]:
            with self.assertRaises(ValueError):
                self.sim(**args)
        d, t = simulate(self.p, self.v, [PICK], "2025", "2026")
        self.assertTrue(d.empty and t.empty)
        self.assertIn("net", d)
        self.assertIn("exit", t)
