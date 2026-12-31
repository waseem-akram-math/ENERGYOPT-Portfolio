"""Reproducible battery dispatch benchmark with rolling-horizon control."""
import numpy as np
import pandas as pd
from scipy.optimize import linprog
import matplotlib.pyplot as plt

CAP, POWER, ETA, COST = 10., 3., .95, 3.

def optimize(prices, initial, terminal=None):
    n=len(prices); p=np.asarray(prices)
    # Variables: charging, discharging, end-of-hour stored energy.
    a=np.zeros((n,3*n)); b=np.zeros(n); b[0]=initial
    for k in range(n):
        a[k,k]=-ETA; a[k,n+k]=1/ETA; a[k,2*n+k]=1
        if k: a[k,2*n+k-1]=-1
    bounds=[(0,POWER)]*(2*n)+[(0,CAP)]*n
    if terminal is not None: bounds[-1]=(terminal,terminal)
    r=linprog(np.r_[p+COST,-p+COST,np.zeros(n)],A_eq=a,b_eq=b,bounds=bounds,method='highs')
    if not r.success: raise RuntimeError(r.message)
    return r.x.reshape(3,n)

def main():
    rng=np.random.default_rng(42); t=np.arange(24*14); h=t%24
    prices=65+24*np.cos((h-19)*2*np.pi/24)+8*np.sin(t*2*np.pi/168)+rng.normal(0,5,len(t))
    # Causal forecast: same hour yesterday; first day uses fixed prior profile.
    forecast=65+24*np.cos((h-19)*2*np.pi/24)
    forecast[24:]=prices[:-24]
    c=[]; d=[]; e=[]; state=5.
    for k in range(len(t)):
        end=min(k+24,len(t)); pred=forecast[k:end].copy()
        # Only the current realized price and previously observed prices are available.
        for j in range(len(pred)):
            if k+j>=24 and k+j-24<k: pred[j]=prices[k+j-24]
        pred[0]=prices[k]
        plan=optimize(pred,state,5. if end==len(t) else None)
        charge,discharge,state=plan[:,0]; c.append(charge); d.append(discharge); e.append(state)
    c,d,e=map(np.asarray,(c,d,e)); oracle=optimize(prices,5.,5.)
    assert np.max(np.abs(e-np.r_[5.,e[:-1]]-ETA*c+d/ETA))<1e-7
    assert e.min()>=-1e-7 and e.max()<=CAP+1e-7 and abs(e[-1]-5)<1e-7
    profit=(prices*(d-c)-COST*(c+d)); upper=np.sum(prices*(oracle[1]-oracle[0])-COST*(oracle[0]+oracle[1]))
    assert profit.sum()<=upper+1e-6
    df=pd.DataFrame(dict(hour=t,price=prices,forecast=forecast,charge=c,discharge=d,energy=e,profit=profit)); df.to_csv('results/dispatch.csv',index=False)
    print(f'MPC profit: EUR {profit.sum():.2f}; perfect foresight bound: EUR {upper:.2f}; forecast MAE: {np.mean(abs(prices[24:]-forecast[24:])):.2f}')
    plt.style.use('dark_background'); fig,ax=plt.subplots(4,1,figsize=(12,10),layout='constrained'); fig.suptitle('ENERGYOPT | Battery dispatch benchmark',fontsize=20)
    ax[0].plot(t[:72],prices[:72],label='Realized',color='#54d6df'); ax[0].plot(t[:72],forecast[:72],label='Forecast',alpha=.7); ax[0].set_ylabel('EUR/MWh'); ax[0].legend()
    ax[1].fill_between(t[:72],e[:72],alpha=.45,color='#54d6df'); ax[1].set_ylabel('Stored MWh'); ax[1].set_ylim(0,10.5)
    ax[2].bar(t[:72],c[:72],label='Charge',color='#54d6df'); ax[2].bar(t[:72],-d[:72],label='Discharge',color='#f4a261'); ax[2].legend(); ax[2].set_ylabel('MW')
    ax[3].plot(t,np.cumsum(profit),label='Rolling MPC',color='#54d6df'); ax[3].plot(t,np.cumsum(prices*(oracle[1]-oracle[0])-COST*(oracle[0]+oracle[1])),label='Perfect foresight'); ax[3].axhline(0,color='gray'); ax[3].legend(); ax[3].set_ylabel('EUR'); ax[3].set_xlabel('Hour')
    for a in ax: a.grid(alpha=.15)
    fig.savefig('results/benchmark.png',dpi=180)
if __name__=='__main__': main()
