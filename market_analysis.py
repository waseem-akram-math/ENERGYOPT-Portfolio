"""Reproduce the historical-price benchmark checks and publication figure."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
def analyze():
    df = pd.read_csv(ROOT / "market_oracle.csv")
    p,c,d,e,g = (df[k].to_numpy(float) for k in ("price","charge","discharge","energy","profit"))
    n = len(df)
    if n == 0 or not np.isfinite(df.to_numpy(float)).all(): raise ValueError("Missing or non-finite data")
    residual = float(np.max(np.abs(e - np.r_[5.,e[:-1]] - .95*c+d/.95)))
    error = float(np.max(np.abs(g-(p*(d-c)-3*(c+d)))))
    simultaneous = float(np.max(np.minimum(c,d)))
    assert residual < 1e-7 and error < 1e-7
    assert min(c.min(),d.min(),e.min())>=-1e-7 and max(c.max(),d.max())<=3+1e-7 and e.max()<=10+1e-7
    assert abs(e[-1]-5)<1e-7 and simultaneous<1e-7
    # The relaxed LP gives an upper bound on the exclusive-mode MILP.
    a = lil_matrix((n,3*n)); rhs=np.zeros(n);rhs[0]=5
    for k in range(n):
        a[k,k]=-.95; a[k,n+k]=1/.95; a[k,2*n+k]=1
        if k:a[k,2*n+k-1]=-1
    sol=linprog(np.r_[p+3,-p+3,np.zeros(n)],A_eq=a.tocsr(),b_eq=rhs,
                bounds=[(0,3)]*(2*n)+[(0,10)]*(n-1)+[(5,5)],method="highs")
    assert sol.success
    gap=float(-sol.fun-g.sum())
    assert abs(gap)<1e-6
    m=dict(observations=n,net_profit=float(g.sum()),price_min=float(p.min()),price_max=float(p.max()),
           price_mean=float(p.mean()),charged_mwh=float(c.sum()),discharged_mwh=float(d.sum()),
           throughput_penalty=float(3*(c+d).sum()),terminal_mwh=float(e[-1]),
           max_balance_residual=residual,max_profit_residual=error,simultaneous_mw=simultaneous,
           relaxed_lp_upper_bound=float(-sol.fun),optimality_gap=gap)
    (ROOT/"market_metrics.json").write_text(json.dumps(m,indent=2))
    t=np.arange(1,n+1)
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,
                         "axes.spines.right":False,"axes.labelcolor":"#293d50","xtick.color":"#536779",
                         "ytick.color":"#536779","axes.edgecolor":"#c8d3df"})
    fig,ax=plt.subplots(4,1,figsize=(11,9),sharex=True,layout="constrained")
    fig.suptitle("ENERGYOPT | Historical-price dispatch benchmark",fontsize=19,fontweight="bold",color="#143347")
    teal="#087d83"; orange="#ce6c29"; blue="#4267a4"
    ax[0].plot(t,p,color=blue,lw=1.6); ax[0].set_ylabel("EUR/MWh");ax[0].set_title("Market price",loc="left",fontweight="bold")
    ax[1].fill_between(t,e,color=teal,alpha=.16,step="post");ax[1].step(t,e,where="post",color=teal,lw=1.6)
    ax[1].axhline(5,ls="--",color="#8594a2",lw=1);ax[1].set_ylim(-.3,10.5);ax[1].set_ylabel("MWh");ax[1].set_title("Stored energy",loc="left",fontweight="bold")
    ax[2].bar(t,c,color=teal,width=.86,label="Charge");ax[2].bar(t,-d,color=orange,width=.86,label="Discharge")
    ax[2].legend(loc="upper right",frameon=False,ncol=2);ax[2].set_ylim(-3.4,3.8);ax[2].set_ylabel("MW");ax[2].set_title("Exclusive dispatch",loc="left",fontweight="bold")
    ax[3].plot(t,g.cumsum(),color=teal,lw=2);ax[3].axhline(0,color="#8594a2",lw=.8);ax[3].scatter(t[-1],g.sum(),color=teal,zorder=3)
    ax[3].annotate(f"EUR {g.sum():,.2f}",(t[-1],g.sum()),xytext=(-8,12),textcoords="offset points",ha="right",weight="bold",color=teal)
    ax[3].set_ylabel("EUR");ax[3].set_xlabel("Observation hour (timestamps unavailable)");ax[3].set_title("Cumulative net profit",loc="left",fontweight="bold")
    for a in ax:
        a.grid(axis="y",alpha=.18);a.set_xlim(1,n+1)
        for day in range(24,n,24):a.axvline(day+.5,color="#9daebd",alpha=.22,lw=.8)
    ax[3].set_xticks([1,24,48,72,96,120,144,168])
    fig.savefig(ROOT/"market_benchmark.png",dpi=220,bbox_inches="tight")
    plt.close(fig)
    print(json.dumps(m,indent=2))
    return df,m
if __name__=="__main__": analyze()
