"""Generate self-contained interactive visualisation; no external JavaScript."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parent
df=pd.read_csv(ROOT/"market_oracle.csv")
data=df.assign(cumulative=df.profit.cumsum()).to_dict(orient="records")
template=r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ENERGYOPT | Market benchmark</title>
<style>
:root{color-scheme:dark;--bg:#08121f;--panel:#101e2d;--line:#26394d;--mute:#a3b6c8;--teal:#5be3cf;--orange:#ffb36b;--blue:#8eb8ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#e9f1fb;font:15px system-ui,Arial,sans-serif}
main{max-width:1450px;margin:auto;padding:36px 32px 28px}header{display:flex;justify-content:space-between;align-items:flex-start;gap:24px}
.logo{font-size:13px;font-weight:800;letter-spacing:2px;color:var(--teal)}h1{font-size:clamp(28px,4vw,47px);line-height:1.07;margin:12px 0}
p{color:var(--mute);line-height:1.5;margin:6px 0}.note{font-size:13px;padding:12px 16px;border:1px solid #6c5840;background:#201e22;border-radius:8px;margin:20px 0}
.tag{border:1px solid #3c726f;color:var(--teal);border-radius:8px;padding:8px 12px;white-space:nowrap;font-size:12px} 
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:22px 0}.metric,.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px}
.metric{padding:18px}.metric small{display:block;color:var(--mute)}.metric strong{display:block;font-size:28px;letter-spacing:-.7px;margin:8px 0 2px}
.metric:first-child strong{color:var(--teal)}.metric em{font-size:12px;font-style:normal;color:var(--mute)}
.control{display:grid;grid-template-columns:1.2fr 2fr;gap:14px;margin-bottom:14px}.panel{padding:18px}
h2{font-size:15px;margin:0 0 6px}h3{font-size:12px;color:var(--mute);font-weight:500;margin:0}
.battery{display:flex;align-items:center;gap:20px;margin-top:18px}.shell{height:55px;flex:1;max-width:240px;border:2px solid #7d9bac;border-radius:10px;padding:5px;position:relative}
.shell:after{content:"";position:absolute;right:-8px;top:17px;width:5px;height:17px;border-radius:2px;background:#7d9bac}.fill{height:100%;border-radius:5px;background:var(--teal);transition:width .15s}
#soc{font-size:27px;font-weight:700}.mode{font-size:12px;color:var(--mute);margin-top:5px}.actions{display:flex;align-items:center;gap:8px;margin:14px 0}
button{color:#e9f1fb;background:#20384e;border:1px solid #3e566a;border-radius:7px;padding:8px 13px;cursor:pointer;font:inherit}
button.primary{color:#08121f;background:var(--teal);border-color:var(--teal);font-weight:700}
input[type=range]{width:100%;accent-color:var(--teal);cursor:pointer} .readout{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.readout small{display:block;color:var(--mute);font-size:11px}.readout strong{font-size:17px;display:block;margin-top:4px}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:14px}.plot{min-width:0}.plot svg{width:100%;display:block;touch-action:pan-y}.legend{display:flex;gap:14px;font-size:12px;color:var(--mute);margin-top:4px}.dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px}
footer{display:flex;justify-content:space-between;gap:18px;margin:19px 0;color:var(--mute);font-size:12px}
@media(max-width:850px){main{padding:22px 15px}.metrics{grid-template-columns:repeat(2,1fr)}.control,.charts{grid-template-columns:1fr}header{display:block}.tag{display:inline-block;margin-top:10px}}
</style></head><body><main>
<header><div><div class="logo">ENERGYOPT</div><h1>Electricity market benchmark</h1><p>Battery energy storage · Physically exclusive dispatch · 168 hourly observations</p></div><div class="tag">Verified numerical constraints</div></header>
<div class="note"><strong>Research benchmark.</strong> Uses the uploaded historical-price export, with all prices known in advance. The supplied ingestion code identifies Open Power System Data, DE-LU, 1–7 Jan 2020 UTC. Source metadata is not embedded in the CSV; results are not live revenue or an out-of-sample forecast.</div>
<div class="metrics">
<div class="metric"><small>Net benchmark profit</small><strong>€1,016.42</strong><em>After throughput penalty</em></div>
<div class="metric"><small>Average price</small><strong>€33.36</strong><em>Per MWh</em></div>
<div class="metric"><small>Energy discharged</small><strong>63.00</strong><em>MWh over 168 hours</em></div>
<div class="metric"><small>Final stored energy</small><strong>5.00</strong><em>MWh · equals initial state</em></div>
</div>
<section class="control"><div class="panel"><h2>Battery state</h2><h3>End of selected hour · capacity 10 MWh</h3><div class="battery"><div class="shell"><div class="fill" id="fill"></div></div><div><div id="soc">50%</div><div class="mode" id="mode">Idle</div></div></div></div>
<div class="panel"><h2>Dispatch playback <span id="hour" style="float:right;color:var(--teal)"></span></h2><input aria-label="Select observation hour" type="range" min="1" max="168" value="1" id="slider">
<div class="actions"><button id="play" class="primary">▶ Play</button><button id="reset">Reset</button><span style="font-size:12px;color:var(--mute)">Select a chart position to inspect the hour</span></div>
<div class="readout"><div><small>PRICE · EUR/MWh</small><strong id="price"></strong></div><div><small>NET POWER · MW (+ discharge)</small><strong id="power"></strong></div><div><small>CUMULATIVE PROFIT · EUR</small><strong id="profit"></strong></div></div></div></section>
<div class="charts">
<section class="panel plot"><h2>Electricity price</h2><h3>Price series · EUR/MWh</h3><svg id="priceplot" viewBox="0 0 635 235" role="img" aria-label="Electricity prices by observation hour"></svg></section>
<section class="panel plot"><h2>State of charge</h2><h3>Stored energy · MWh</h3><svg id="energyplot" viewBox="0 0 635 235" role="img" aria-label="Battery energy by hour"></svg></section>
<section class="panel plot"><h2>Charge and discharge</h2><h3>Grid power · MW</h3><svg id="dispatchplot" viewBox="0 0 635 235" role="img" aria-label="Charging and discharging power"></svg><div class="legend"><span><i class="dot" style="background:var(--teal)"></i>Charge</span><span><i class="dot" style="background:var(--orange)"></i>Discharge (shown negative)</span></div></section>
<section class="panel plot"><h2>Cumulative net profit</h2><h3>Revenue less purchases and throughput penalty · EUR</h3><svg id="profitplot" viewBox="0 0 635 235" role="img" aria-label="Cumulative net profit"></svg></section>
</div><footer><span>10 MWh · 3 MW · 95% charge and discharge efficiency · €3/MWh throughput penalty</span><span>Independent linear relaxation agrees within numerical tolerance.</span></footer>
</main><script>
const data=__DATA__, N=data.length, W=635,H=235,L=53,R=20,T=12,B=32, PW=W-L-R,PH=H-T-B;
const ns="http://www.w3.org/2000/svg";
const el=(tag,attrs={},txt)=>{const a=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))a.setAttribute(k,v);if(txt!==undefined)a.textContent=txt;return a};
const x=i=>L+i*PW/(N-1);
const charts=[
 {id:"priceplot",values:[0,15,30,45,60],key:"price",color:"#8eb8ff"},
 {id:"energyplot",values:[0,2.5,5,7.5,10],key:"energy",color:"#5be3cf",fill:true},
 {id:"dispatchplot",values:[-3,-1.5,0,1.5,3],bars:true},
 {id:"profitplot",values:[-200,0,300,600,900,1200],key:"cumulative",color:"#5be3cf",fill:true}
];
let index=0, timer=null;
for(const c of charts){
 const s=document.getElementById(c.id), min=c.values[0],max=c.values.at(-1), y=v=>T+(max-v)*PH/(max-min);
 c.svg=s;c.y=y;
 for(const v of c.values){s.append(el("line",{x1:L,x2:W-R,y1:y(v),y2:y(v),stroke:v===0?"#496176":"#23384a","stroke-width":1}));s.append(el("text",{x:L-8,y:y(v)+4,fill:"#a3b6c8","font-size":11,"text-anchor":"end"},v))}
 for(const h of [1,24,48,72,96,120,144,168]){let xx=x(h-1);s.append(el("line",{x1:xx,x2:xx,y1:T,y2:H-B,stroke:"#23384a","stroke-dasharray":"3 5"}));s.append(el("text",{x:xx,y:H-10,fill:"#a3b6c8","font-size":11,"text-anchor":"middle"},h))}
 if(c.bars){for(let i=0;i<N;i++){const d=data[i];for(const [v,col] of [[d.charge,"#5be3cf"],[-d.discharge,"#ffb36b"]]){s.append(el("rect",{x:x(i)-1.4,y:Math.min(y(v),y(0)),width:2.8,height:Math.abs(y(v)-y(0)),fill:col,rx:.5}))}}}
 else {const pts=data.map((d,i)=>[x(i),y(d[c.key])]);const path=pts.map((p,i)=>(i?"L":"M")+p.join(",")).join(" ");
 if(c.fill)s.append(el("path",{d:path+" L"+x(N-1)+","+y(0)+" L"+x(0)+","+y(0)+" Z",fill:c.color,opacity:.10}));
 s.append(el("path",{d:path,stroke:c.color,"stroke-width":1.8,fill:"none","stroke-linejoin":"round"}))}
 c.cursor=el("line",{y1:T,y2:H-B,stroke:"#ffffff","stroke-width":1.2,"stroke-dasharray":"4 3"});s.append(c.cursor);
 if(!c.bars){c.point=el("circle",{r:4,fill:c.color,stroke:"#08121f","stroke-width":1.2});s.append(c.point)}
 s.addEventListener("pointerdown",e=>{const box=s.getBoundingClientRect();setHour(Math.max(0,Math.min(N-1,Math.round(((e.clientX-box.left)*W/box.width-L)*(N-1)/PW))))});
}
function setHour(i){index=i;const d=data[i];document.getElementById("slider").value=i+1;document.getElementById("hour").textContent="Hour "+(i+1)+" / "+N;
 const pct=Math.max(0,Math.min(100,d.energy*10));document.getElementById("fill").style.width=pct+"%";document.getElementById("soc").textContent=pct.toFixed(1)+"%";
 document.getElementById("mode").textContent=d.charge>1e-6?"Charging · "+d.charge.toFixed(2)+" MW":d.discharge>1e-6?"Discharging · "+d.discharge.toFixed(2)+" MW":"Idle";
 document.getElementById("price").textContent="€"+d.price.toFixed(2);document.getElementById("power").textContent=(d.discharge-d.charge).toFixed(2);
 document.getElementById("profit").textContent="€"+d.cumulative.toFixed(2);
 for(const c of charts){c.cursor.setAttribute("x1",x(i));c.cursor.setAttribute("x2",x(i));if(c.point){c.point.setAttribute("cx",x(i));c.point.setAttribute("cy",c.y(d[c.key]))}}}
function pause(){if(timer!==null)clearInterval(timer);timer=null;document.getElementById("play").textContent="▶ Play"}
document.getElementById("play").onclick=()=>{if(timer!==null){pause();return}if(index===N-1)setHour(0);document.getElementById("play").textContent="Ⅱ Pause";timer=setInterval(()=>{if(index>=N-1){pause();return}setHour(index+1)},150)};
document.getElementById("reset").onclick=()=>{pause();setHour(0)};
document.getElementById("slider").oninput=e=>{pause();setHour(Number(e.target.value)-1)};
setHour(0);
</script></body></html>'''
(ROOT/"market_dashboard.html").write_text(template.replace("__DATA__",json.dumps(data,allow_nan=False)),encoding="utf-8")
