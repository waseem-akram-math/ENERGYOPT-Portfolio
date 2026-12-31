import unittest
import numpy as np
from energyopt import optimize, ETA, CAP, POWER
from market_validation import dispatch
from risk import solve, scenarios

class TestDispatch(unittest.TestCase):
    def test_idle_flat_price(self):
        c,d,e=optimize(np.full(24,50.),5.,5.)
        self.assertLess(np.sum(c+d),1e-6)
    def test_negative_price_exclusivity(self):
        df=dispatch(np.r_[np.full(12,-100.),np.full(12,100.)])
        self.assertLess(np.minimum(df.charge,df.discharge).max(),1e-7)
        np.testing.assert_allclose(df.energy-np.r_[5.,df.energy[:-1]],ETA*df.charge-df.discharge/ETA,atol=1e-7)
        self.assertAlmostEqual(df.energy.iloc[-1],5.)
        self.assertGreaterEqual(df.energy.min(),-1e-7)
        self.assertLessEqual(df.energy.max(),CAP+1e-7)
        self.assertLessEqual(max(df.charge.max(),df.discharge.max()),POWER+1e-7)
    def test_positive_price_agreement(self):
        p=np.linspace(20,100,24); c,d,e=optimize(p,5.,5.)
        self.assertAlmostEqual(dispatch(p).profit.sum(),sum(p*(d-c)-3*(c+d)),places=5)
    def test_risk_schedule(self):
        c,d,e=solve(scenarios(np.random.default_rng(42),20),.5)
        self.assertAlmostEqual(e[-1],5.)
        self.assertLess(np.minimum(c,d).max(),1e-7)
    def test_invalid_prices(self):
        with self.assertRaises(ValueError): dispatch([np.nan])
