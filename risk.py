"""Scenario-based open-loop dispatch: mean profit versus lower-tail CVaR."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
import matplotlib.pyplot as plt
from energyopt import CAP, POWER, ETA, COST
ROOT=Path(__file__).resolve().parent

def solve(paths, weight=0., alpha=.1):
    m,n=paths.shape
    # x = charge, discharge, energy, tail threshold, shortfalls
    profits=np.c_[-paths-COST,paths-COST,np.zeros((m,n))]
    a=np.zeros((n,3*n+1+m)); b=np.zeros(n); b[0]=5
    for k in range(n):
        a[k,k]=-ETA; a[k,n+k]=1/ETA; a[k,2*n+k]=1
        if k:a[k,2*n+k-1]=-1
    ub=np.c_[-profits,np.ones(m),-np.eye(m)]
    obj=np.r_[-(1-weight)*profits.mean(axis=0),-weight,np.full(m,weight/(alpha*m))]
    bounds=[(0,POWER)]*(2*n)+[(0,CAP)]*(n-1)+[(5,5)]+[(None,None)]+[(0,None)]*m
    r=linprog(obj,A_ub=ub,b_ub=np.zeros(m),A_eq=a,b_eq=b,bounds=bounds,method='highs')
    if not r.success:raise RuntimeError(r.message)
    c,d,e=r.x[:3*n].reshape(3,n)
    assert np.max(abs(e-np.r_[5,e[:-1]]-ETA*c+d/ETA))<1e-7
    return c,d,e

def scenarios(rng,m):
    h=np.arange(24); base=65+24*np.cos((h-19)*2*np.pi/24)
    noise=rng.normal(0,10,(m,24))
    for k in range(1,24):noise[:,k]+=.65*noise[:,k-1]
    return np.maximum(1,base+noise+rng.normal(0,9,(m,1)))

def main():
    rng=np.random.default_rng(2026); train=scenarios(rng,150); test=scenarios(rng,2000)
    rows=[]; distributions={}; schedules={}
    for w in [0,.25,.5,.75,1]:
        c,d,e=solve(train,w); p=test@(d-c)-COST*sum(c+d)
        rows.append(dict(risk_weight=w,mean_profit=p.mean(),cvar_10=np.sort(p)[:200].mean(),loss_probability=(p<0).mean()))
        distributions[w]=p; schedules[w]=e
    df=pd.DataFrame(rows); df.to_csv(ROOT/'results/risk_metrics.csv',index=False); print(df.to_string(index=False))
    plt.style.use('dark_background'); fig,ax=plt.subplots(2,2,figsize=(12,8),layout='constrained'); fig.suptitle('ENERGYOPT | Scenario risk laboratory',fontsize=20)
    ax[0,0].plot(np.arange(24),np.quantile(train,[.1,.5,.9],axis=0).T); ax[0,0].set(title='Training price quantiles',ylabel='EUR/MWh')
    for w in [0,.5,1]:
        ax[0,1].hist(distributions[w],bins=40,density=True,histtype='step',label=f'Risk weight {w}'); ax[1,0].step(range(24),schedules[w],label=str(w))
    ax[0,1].legend(); ax[0,1].set(title='Independent scenario profits',xlabel='EUR'); ax[1,0].legend(); ax[1,0].set(title='Battery schedule',ylabel='MWh',xlabel='Hour')
    ax[1,1].plot(df.cvar_10,df.mean_profit,'o-'); ax[1,1].set(title='Risk–return tradeoff',xlabel='Lower-tail CVaR (EUR)',ylabel='Mean profit (EUR)')
    for a in ax.flat:a.grid(alpha=.15)
    fig.savefig(ROOT/'results/risk_benchmark.png',dpi=180)
if __name__=='__main__':main()
