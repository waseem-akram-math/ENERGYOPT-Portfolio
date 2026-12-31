"""Build a portable, offline interactive dashboard from experiment outputs."""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
ROOT=Path(__file__).resolve().parent

def main():
    d,f,m,r=[pd.read_csv(ROOT/'results'/name) for name in ['dispatch.csv','forecast.csv','forecast_metrics.csv','risk_metrics.csv']]
    fig=make_subplots(rows=3,cols=2,subplot_titles=['01 / Electricity price','02 / Battery state of charge','03 / Dispatch power','04 / Cumulative trading profit','05 / Out-of-sample forecast','06 / Risk–return frontier'],vertical_spacing=.11,horizontal_spacing=.12)
    def line(x,y,name,row,col,color,**kw):
        fig.add_trace(go.Scatter(x=x,y=y,name=name,line=dict(color=color,width=2),**kw),row=row,col=col)
    teal='#39d9c8'; amber='#ffbc70'; blue='#83aaff'
    line(d.hour,d.price,'Realized price',1,1,teal); line(d.hour,d.forecast,'Seasonal forecast',1,1,amber)
    line(d.hour,d.energy*10,'State of charge',1,2,teal,fill='tozeroy'); fig.update_yaxes(range=[0,105],row=1,col=2)
    fig.add_trace(go.Bar(x=d.hour,y=d.charge,name='Charge',marker_color=teal),row=2,col=1)
    fig.add_trace(go.Bar(x=d.hour,y=-d.discharge,name='Discharge',marker_color=amber),row=2,col=1)
    line(d.hour,d.profit.cumsum(),'MPC profit',2,2,teal,fill='tozeroy')
    line(f.hour,f.actual,'Actual test price',3,1,teal); line(f.hour,f.ml,'ML forecast',3,1,blue); line(f.hour,f.persistence,'Persistence',3,1,amber)
    fig.add_trace(go.Scatter(x=r.cvar_10,y=r.mean_profit,mode='lines+markers+text',text=[f'λ={w:g}' for w in r.risk_weight],textposition='top center',marker=dict(size=10,color=teal),name='CVaR strategies',customdata=r.loss_probability,hovertemplate='CVaR €%{x:.2f}<br>Mean €%{y:.2f}<br>Loss probability %{customdata:.2%}<extra></extra>'),row=3,col=2)
    for row,col,unit in [(1,1,'EUR/MWh'),(1,2,'%'),(2,1,'MW'),(2,2,'EUR'),(3,1,'EUR/MWh'),(3,2,'Mean profit · EUR')]: fig.update_yaxes(title_text=unit,row=row,col=col,gridcolor='#25364a')
    fig.update_xaxes(title_text='Lower-tail CVaR · EUR',row=3,col=2)
    fig.update_layout(template='plotly_dark',paper_bgcolor='#101b2c',plot_bgcolor='#101b2c',height=950,margin=dict(t=65,l=65,r=35,b=75),legend=dict(orientation='h',y=-.07),font=dict(family='Arial',color='#dce8f4'),barmode='relative')
    for a in fig.layout.annotations:a.font.size=15
    charts=fig.to_html(full_html=False,include_plotlyjs=True,config={'displaylogo':False,'responsive':True})
    ml=m.set_index('strategy').loc['ML']; baseline=m.set_index('strategy').loc['Persistence']; reduction=1-ml.MAE/baseline.MAE
    cards=''.join(f'<div class="metric"><small>{label}</small><strong>{value}</strong></div>' for label,value in [('MPC net profit',f'€{d.profit.sum():,.2f}'),('ML forecast MAE',f'{ml.MAE:.2f} €/MWh'),('MAE reduction',f'{reduction:.1%}'),('Battery capacity','10 MWh')])
    html=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ENERGYOPT | Research dashboard</title><style>body{{margin:0;background:#091322;color:#e5edf7;font:16px Arial}}main{{max-width:1450px;margin:auto;padding:32px}}h1{{font-size:42px;margin:12px 0}}small{{color:#a7bacd}}.tag{{color:#39d9c8;letter-spacing:2px}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:25px 0}}.metric{{background:#15243a;padding:20px;border-radius:12px;border:1px solid #293d54}}strong{{display:block;font-size:28px;margin-top:12px}}aside{{padding:16px;border-left:3px solid #ffbc70;background:#15243a;line-height:1.6}}footer{{color:#a7bacd;margin-top:24px}}</style><main><div class="tag">ENERGYOPT / COMPUTATIONAL RESEARCH</div><h1>Energy asset intelligence</h1><p>Battery dispatch · Predictive control · Forecasting · Scenario risk</p><aside>Research prototype — synthetic market data only. Panels 01–04, 05 and 06 represent separate experiments, not one integrated backtest. Risk analysis is open-loop. Zoom, hover and toggle traces to explore.</aside><div class="metrics">{cards}</div>{charts}<footer>Reproducible experiments | 95% charge/discharge efficiency | 3 MW power limit | €3/MWh throughput penalty</footer></main></html>'''
    (ROOT/'dashboard.html').write_text(html,encoding='utf-8')
if __name__=='__main__':main()
