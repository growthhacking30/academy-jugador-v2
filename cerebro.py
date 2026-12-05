# -*- coding: utf-8 -*-
"""Cerebro de aprendizaje: genera web/aprendizaje.html con métricas y una red neuronal de LO QUE YA RESOLVISTE.
Solo se incluye la información de los niveles superados (los demás aparecen como un contador, sin contenido).
Sin dependencias ni internet: un solo HTML con canvas."""
import json, os, html

def build(data, web_dir):
    """data = {player, char_short, rank, points, total, levels:[{id,title,module,mod_name,color,learn,tools,explain,pts,secs,hints,fails,par}], modules:{id:{name,color,total}}}"""
    os.makedirs(web_dir, exist_ok=True)
    fn = os.path.join(web_dir, "aprendizaje.html")
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    open(fn, "w", encoding="utf-8").write(TPL.replace("__DATA__", blob).replace("__TITLE__", html.escape(f"Cerebro de {data.get('player', '')}")))
    return fn

TPL = r"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ · GrowthHacking 3.0</title>
<style>
:root{--bg:#070b14;--card:#0f1626;--line:#1c2740;--tx:#e6edf7;--dim:#8a97b2;--ac:#35e0a1;--ac2:#4aa8ff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(1200px 600px at 20% -10%,#12203a,var(--bg));color:var(--tx);font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif}
header{padding:22px 18px 6px}h1{margin:0;font-size:22px;letter-spacing:.3px}h1 b{color:var(--ac)}.sub{color:var(--dim);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;padding:12px 18px}
.m{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px}.m .v{font-size:26px;font-weight:700}.m .l{color:var(--dim);font-size:12px}
.sec{padding:6px 18px}.sec h2{font-size:15px;margin:14px 0 8px;color:var(--ac2);text-transform:uppercase;letter-spacing:1px}
.bar{display:flex;align-items:center;gap:10px;margin:6px 0;font-size:13px}.bar .n{width:46%;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.bar .t{flex:1;height:10px;background:#16203a;border-radius:6px;overflow:hidden}.bar .t i{display:block;height:100%;border-radius:6px}.bar .p{width:44px;text-align:right;color:var(--dim)}
#wrap{margin:8px 18px;background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:auto;position:relative}
canvas{display:block}#tools{padding:8px 18px;display:flex;gap:8px;flex-wrap:wrap}
input{flex:1;min-width:160px;background:#0b1222;border:1px solid var(--line);color:var(--tx);border-radius:10px;padding:9px 12px}
button{background:#0b1222;border:1px solid var(--line);color:var(--tx);border-radius:10px;padding:9px 12px;cursor:pointer}
#info{margin:10px 18px 30px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;min-height:90px}
#info h3{margin:0 0 4px}#info .tag{display:inline-block;font-size:12px;padding:2px 8px;border-radius:99px;border:1px solid var(--line);color:var(--dim);margin:2px 4px 2px 0}
#info li{margin:3px 0}.lock{color:var(--dim);font-size:13px;padding:0 18px 4px}
</style></head><body>
<header><h1>🧠 Cerebro de aprendizaje · <b id="pl"></b></h1><div class="sub" id="sb"></div></header>
<div class="grid" id="mets"></div>
<div class="sec"><h2>Dominio por tema</h2><div id="mods"></div></div>
<div class="sec"><h2>Curva de aprendizaje</h2><canvas id="curve" height="130" style="width:100%;background:var(--card);border:1px solid var(--line);border-radius:14px"></canvas></div>
<div class="sec"><h2>Red neuronal de lo aprendido</h2><div class="sub">Herramientas → niveles resueltos → temas → tú. Toca un nodo para consultar su información. Solo existen los niveles que ya resolviste.</div></div>
<div id="tools"><input id="q" placeholder="Buscar un concepto, herramienta o nivel…"><button id="rs">Reiniciar vista</button></div>
<div id="wrap"><canvas id="net"></canvas></div>
<div class="lock" id="lk"></div>
<div id="info"><span style="color:var(--dim)">Toca un nodo de la red para ver lo que aprendiste ahí.</span></div>
<script>
const D=__DATA__;
const $=s=>document.querySelector(s),esc=s=>String(s==null?'':s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const L=D.levels;$('#pl').textContent=D.player;$('#sb').textContent=D.char_short+' · '+D.rank+' · '+D.points+' pts · actualizado '+new Date().toLocaleDateString('es-MX');
const n=L.length,tot=D.total||n;
const sum=(a,f)=>a.reduce((x,y)=>x+f(y),0),avg=(a,f)=>a.length?sum(a,f)/a.length:0;
const clean=L.filter(l=>l.fails===0).length,nohint=L.filter(l=>l.hints===0).length,inpar=L.filter(l=>l.secs<=l.par).length;
const mastery=n?Math.round(avg(L,l=>Math.max(0,Math.min(1,(l.pts)/110)))*100):0;
const M=[['Niveles resueltos',n+' / '+tot],['Dominio global',mastery+'%'],['Sin fallos',n?Math.round(100*clean/n)+'%':'–'],['Sin pistas',n?Math.round(100*nohint/n)+'%':'–'],
['Dentro del tiempo',n?Math.round(100*inpar/n)+'%':'–'],['Tiempo medio',n?Math.round(avg(L,l=>l.secs))+' s':'–'],['Herramientas vistas',new Set(L.flatMap(l=>l.tools)).size],['Temas tocados',new Set(L.map(l=>l.module)).size]];
$('#mets').innerHTML=M.map(m=>`<div class="m"><div class="v">${m[1]}</div><div class="l">${m[0]}</div></div>`).join('');
const mods={};L.forEach(l=>{(mods[l.module]=mods[l.module]||{n:0,s:0,name:l.mod_name,color:l.color}).n++;mods[l.module].s+=l.pts});
$('#mods').innerHTML=Object.keys(mods).map(k=>{const m=mods[k],tt=(D.modules[k]||{}).total||m.n,p=Math.round(100*m.n/tt),q=Math.round(100*m.s/(m.n*110));
return `<div class="bar"><div class="n">${esc(m.name)}</div><div class="t"><i style="width:${p}%;background:${m.color}"></i></div><div class="p">${m.n}/${tt}</div><div class="p">${q}%</div></div>`}).join('')||'<div class="sub">Resuelve tu primer nivel para ver tu dominio.</div>';
$('#lk').textContent=(tot-n)>0?`🔒 ${tot-n} nivel(es) por resolver: su información se desbloquea al superarlos.`:'🏆 Ruta completa: toda la información está desbloqueada.';
// curva
(function(){const c=$('#curve'),r=devicePixelRatio||1,w=c.clientWidth||320,h=130;c.width=w*r;c.height=h*r;const g=c.getContext('2d');g.scale(r,r);
g.strokeStyle='#1c2740';for(let i=0;i<4;i++){g.beginPath();g.moveTo(0,10+i*34);g.lineTo(w,10+i*34);g.stroke()}
if(!n){g.fillStyle='#8a97b2';g.fillText('Sin datos aún',12,70);return}
const dx=n>1?(w-30)/(n-1):0;let acc=0;const P=L.map((l,i)=>[15+i*dx,l.pts]);
g.strokeStyle='#35e0a1';g.lineWidth=2;g.beginPath();P.forEach((p,i)=>{const y=118-p[1]/110*100;i?g.lineTo(p[0],y):g.moveTo(p[0],y)});g.stroke();
g.fillStyle='#35e0a1';P.forEach(p=>{g.beginPath();g.arc(p[0],118-p[1]/110*100,3,0,7);g.fill()});
g.strokeStyle='#4aa8ff';g.setLineDash([4,4]);g.beginPath();L.forEach((l,i)=>{const y=118-Math.min(1,l.par/Math.max(l.secs,1))*100;const x=15+i*dx;i?g.lineTo(x,y):g.moveTo(x,y)});g.stroke();g.setLineDash([]);
g.fillStyle='#8a97b2';g.font='11px system-ui';g.fillText('verde: puntaje · azul: velocidad vs tiempo objetivo',8,12)})();
// red
const nodes=[],edges=[],byId={};function add(o){o.x=0;o.y=0;nodes.push(o);byId[o.id]=o;return o}
const toolSet=[...new Set(L.flatMap(l=>l.tools))].sort(),modIds=Object.keys(mods);
toolSet.forEach(t=>add({id:'t:'+t,kind:'tool',col:0,label:t,color:'#4aa8ff',r:6,tools:[t]}));
L.forEach(l=>add({id:'l:'+l.id,kind:'level',col:1,label:l.id+' · '+l.title,color:l.color,r:5+Math.round(5*l.pts/110),lv:l}));
modIds.forEach(k=>add({id:'m:'+k,kind:'mod',col:2,label:mods[k].name,color:mods[k].color,r:9+Math.min(8,mods[k].n),mod:k}));
add({id:'me',kind:'me',col:3,label:D.player,color:'#35e0a1',r:18});
L.forEach(l=>{l.tools.forEach(t=>edges.push(['t:'+t,'l:'+l.id]));edges.push(['l:'+l.id,'m:'+l.module])});modIds.forEach(k=>edges.push(['m:'+k,'me']));
const cv=$('#net'),ctx=cv.getContext('2d');let sel=null,filt='',ph=0,W=0,H=0;
function layout(){const wr=$('#wrap').clientWidth||340;W=Math.max(wr,640);const cols=[0,1,2,3].map(c=>nodes.filter(x=>x.col===c));const rowh=24,mx=Math.max(...cols.map(c=>c.length),4);H=Math.max(300,mx*rowh+40);
const xs=[70,W*0.40,W*0.72,W-60];cols.forEach((c,i)=>c.forEach((nd,j)=>{nd.x=xs[i];nd.y=20+(j+.5)*(H-40)/c.length}));
const r=devicePixelRatio||1;cv.width=W*r;cv.height=H*r;cv.style.width=W+'px';cv.style.height=H+'px';ctx.setTransform(r,0,0,r,0,0)}
function match(nd){if(!filt)return true;const t=(nd.label+' '+(nd.lv?nd.lv.learn.join(' ')+nd.lv.explain.join(' '):'')).toLowerCase();return t.includes(filt)}
function conn(a,b){return sel&&(a===sel||b===sel)}
function draw(){ph+=.02;ctx.clearRect(0,0,W,H);
edges.forEach(e=>{const a=byId[e[0]],b=byId[e[1]];const on=conn(a,b),dim=filt&&!(match(a)&&match(b));ctx.strokeStyle=on?'#35e0a1':dim?'rgba(80,100,140,.08)':'rgba(120,150,210,.22)';ctx.lineWidth=on?1.8:1;
ctx.beginPath();ctx.moveTo(a.x,a.y);const mx=(a.x+b.x)/2;ctx.bezierCurveTo(mx,a.y,mx,b.y,b.x,b.y);ctx.stroke();
if(on||(!filt&&Math.random()<.002)){const t=(ph*2+a.y*.01)%1,x=a.x+(b.x-a.x)*t,y=a.y+(b.y-a.y)*t;ctx.fillStyle='#35e0a1';ctx.beginPath();ctx.arc(x,y,2.2,0,7);ctx.fill()}});
nodes.forEach(nd=>{const m=match(nd),on=nd===sel;ctx.globalAlpha=m?1:.18;const pu=nd.kind==='me'?2*Math.sin(ph*3):0;
ctx.shadowColor=nd.color;ctx.shadowBlur=on?20:6;ctx.fillStyle=nd.color;ctx.beginPath();ctx.arc(nd.x,nd.y,nd.r+pu+(on?3:0),0,7);ctx.fill();ctx.shadowBlur=0;
ctx.fillStyle='#e6edf7';ctx.font=(nd.kind==='mod'||nd.kind==='me'?'600 12px':'11px')+' system-ui';ctx.textAlign=nd.col===0?'left':nd.col===3?'right':nd.col===1?'center':'right';
const lab=nd.label.length>34?nd.label.slice(0,33)+'…':nd.label;const ox=nd.col===0?nd.r+6:nd.col===1?0:-(nd.r+6);
if(nd.kind!=='level'||on||W>900||m&&filt)ctx.fillText(lab,nd.x+ox,nd.y+(nd.col===1?-nd.r-5:4));ctx.globalAlpha=1});
if(!n){ctx.fillStyle='#8a97b2';ctx.font='14px system-ui';ctx.textAlign='center';ctx.fillText('Tu red está vacía: resuelve un nivel y nacerá la primera neurona.',W/2,H/2)}
requestAnimationFrame(draw)}
function show(nd){sel=nd;let h='';
if(nd.kind==='level'){const l=nd.lv;h=`<h3>Nivel ${l.id} · ${esc(l.title)}</h3><span class="tag">${esc(l.mod_name)}</span><span class="tag">${l.pts} pts</span><span class="tag">${l.secs}s (objetivo ${l.par}s)</span><span class="tag">${l.hints} pistas</span><span class="tag">${l.fails} fallos</span>
<p><b>Lo que aprendiste</b></p><ul>${l.learn.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>${l.explain.length?`<p><b>Claves de la práctica</b></p><ul>${l.explain.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''}
${l.tools.length?`<p><b>Herramientas</b>: ${l.tools.map(t=>`<span class="tag">${esc(t)}</span>`).join('')}</p>`:''}`}
else if(nd.kind==='tool'){const ls=L.filter(l=>l.tools.includes(nd.tools[0]));h=`<h3>🧰 ${esc(nd.label)}</h3><p>Usada en ${ls.length} nivel(es) que ya resolviste:</p><ul>${ls.map(l=>`<li>Nivel ${l.id} · ${esc(l.title)}</li>`).join('')}</ul>`}
else if(nd.kind==='mod'){const ls=L.filter(l=>String(l.module)===nd.mod);h=`<h3>${esc(nd.label)}</h3><p>${ls.length} de ${(D.modules[nd.mod]||{}).total||ls.length} niveles resueltos · dominio ${Math.round(100*sum(ls,l=>l.pts)/(ls.length*110))}%</p><ul>${ls.map(l=>`<li>Nivel ${l.id} · ${esc(l.title)} <span class="tag">${l.pts} pts</span></li>`).join('')}</ul>`}
else h=`<h3>🧠 ${esc(D.player)}</h3><p>${n} neuronas-nivel, ${toolSet.length} herramientas y ${modIds.length} temas conectados. Dominio global: <b>${mastery}%</b>.</p>`;
$('#info').innerHTML=h;$('#info').scrollIntoView({behavior:'smooth',block:'nearest'})}
cv.addEventListener('click',e=>{const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;let best=null,bd=1e9;nodes.forEach(nd=>{const d=Math.hypot(nd.x-x,nd.y-y);if(d<bd){bd=d;best=nd}});if(best&&bd<22)show(best);else{sel=null}});
$('#q').addEventListener('input',e=>{filt=e.target.value.trim().toLowerCase()});$('#rs').onclick=()=>{sel=null;filt='';$('#q').value=''};
addEventListener('resize',layout);layout();draw();
</script></body></html>"""
