"""Hourly DE-LU price ingestion and physically exclusive battery dispatch.
Offline synthetic stress test is the default; --live requires internet.
"""
import argparse
import json
from urllib.request import urlopen
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
from energyopt import CAP, POWER, ETA, COST
ROOT = Path(__file__).resolve().parent

def dispatch(prices, initial=5., terminal=5.):
    p = np.asarray(prices, dtype=float)
    n = len(p)
    if n == 0 or not np.isfinite(p).all():
        raise ValueError('Prices must be finite and nonempty')
    a = np.zeros((3*n,4*n)); lo = np.zeros(3*n); hi = np.zeros(3*n)
    lo[0] = hi[0] = initial
    for k in range(n):
        a[k,k] = -ETA; a[k,n+k] = 1/ETA; a[k,2*n+k] = 1
        if k: a[k,2*n+k-1] = -1
        a[n+k,k] = 1; a[n+k,3*n+k] = -POWER
        a[2*n+k,n+k] = 1; a[2*n+k,3*n+k] = POWER
        lo[n+k] = lo[2*n+k] = -np.inf; hi[2*n+k] = POWER
    lower = np.zeros(4*n); upper = np.r_[np.full(2*n,POWER),np.full(n,CAP),np.ones(n)]
    lower[3*n-1] = upper[3*n-1] = terminal
    result = milp(np.r_[p+COST,-p+COST,np.zeros(2*n)],integrality=np.r_[np.zeros(3*n),np.ones(n)],bounds=Bounds(lower,upper),constraints=LinearConstraint(a,lo,hi))
    if not result.success: raise RuntimeError(result.message)
    c,d,e,_ = result.x.reshape(4,n)
    return pd.DataFrame(dict(price=p,charge=c,discharge=d,energy=e,profit=p*(d-c)-COST*(c+d)))

def fetch():
    url = (
        "https://data.open-power-system-data.org/"
        "time_series/2020-10-06/"
        "time_series_60min_singleindex.csv"
    )

    print("Downloading historical market data...")

    df = pd.read_csv(
        url,
        usecols=[
            "utc_timestamp",
            "DE_LU_price_day_ahead"
        ]
    )

    df["utc_timestamp"] = pd.to_datetime(
        df["utc_timestamp"], utc=True
    )

    s = df.set_index(
        "utc_timestamp"
    )["DE_LU_price_day_ahead"].sort_index()

    s = s.loc["2020-01-01":"2020-01-07"]

    if len(s) != 168:
        raise ValueError("Incomplete market data")

    if s.index.has_duplicates or s.isna().any():
        raise ValueError("Invalid market data")

    if not (
        s.index.to_series().diff().dropna()
        == pd.Timedelta(hours=1)
    ).all():
        raise ValueError("Non-consecutive hourly data")

    print("Source: Open Power System Data")
    print("Observations:", len(s))
    print("Minimum price:", s.min())
    print("Maximum price:", s.max())

    return s

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--live',action='store_true'); args=parser.parse_args()
    prices=fetch() if args.live else 45+90*np.cos((np.arange(24)-19)*2*np.pi/24)
    df=dispatch(prices); df.to_csv(ROOT/'results'/('market_oracle.csv' if args.live else 'negative_price_stress.csv'),index=False)
    print(f'Perfect foresight benchmark: EUR {df.profit.sum():.2f}; simultaneous operation: {np.max(np.minimum(df.charge,df.discharge)):.3g} MW')
