"""Causal walk-forward forecast benchmark on synthetic hourly prices."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
import matplotlib.pyplot as plt
from energyopt import optimize, COST

ROOT=Path(__file__).resolve().parent

def features(t, history):
    return [np.sin(2*np.pi*t/24),np.cos(2*np.pi*t/24),np.sin(2*np.pi*t/168),np.cos(2*np.pi*t/168),history[t-24],history[t-168]]

def main():
    rng=np.random.default_rng(42); t=np.arange(24*84)
    p=65+24*np.cos((t%24-19)*2*np.pi/24)+8*np.sin(t*2*np.pi/168)+rng.normal(0,5,len(t))
    start=24*70
    X=np.array([features(k,p) for k in range(168,start)])
    model=HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,random_state=42).fit(X,p[168:start])
    records=[]; states={'ML':5.,'Persistence':5.}; profits={k:[] for k in states}
    for k in range(start,len(p)):
        end=min(k+24,len(p)); idx=np.arange(k,end)
        ml=model.predict(np.array([features(j,p) for j in idx])); base=p[idx-24].copy()
        records.append((k,p[k],ml[0],base[0]))
        for name,pred in [('ML',ml),('Persistence',base)]:
            pred[0]=p[k]; c,d,e=optimize(pred,states[name],5. if end==len(p) else None)[:,0]
            assert abs(e-states[name]-.95*c+d/.95)<1e-7
            states[name]=e; profits[name].append(p[k]*(d-c)-COST*(c+d))
    assert all(abs(s-5)<1e-7 for s in states.values())
    df=pd.DataFrame(records,columns=['hour','actual','ml','persistence']); df.to_csv(ROOT/'results/forecast.csv',index=False)
    metrics=pd.DataFrame([{'strategy':name,'MAE':np.mean(abs(df.actual-df[col])),'RMSE':np.sqrt(np.mean((df.actual-df[col])**2)),'profit_EUR':sum(profits[name])} for name,col in [('ML','ml'),('Persistence','persistence')]])
    metrics.to_csv(ROOT/'results/forecast_metrics.csv',index=False); print(metrics.to_string(index=False))
    plt.style.use('dark_background'); fig,ax=plt.subplots(2,1,figsize=(12,7),layout='constrained'); fig.suptitle('ENERGYOPT | Out-of-sample forecast & dispatch')
    for col in ['actual','ml','persistence']: ax[0].plot(df.hour[:96],df[col][:96],label=col)
    ax[0].set_ylabel('EUR/MWh'); ax[0].legend()
    for name,v in profits.items(): ax[1].plot(np.arange(len(v))/24,np.cumsum(v),label=name)
    ax[1].set(xlabel='Test day',ylabel='Cumulative net profit (EUR)'); ax[1].legend()
    for a in ax:a.grid(alpha=.2)
    fig.savefig(ROOT/'results/forecast_benchmark.png',dpi=180)
if __name__=='__main__':main()
