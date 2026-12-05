# -*- coding: utf-8 -*-
"""Genera una página HTML autónoma (sin internet) con el planeta en 3D y el mapa plano, con los puntos de las misiones."""
import json, mapa

def land_points(step=2.5):
    pts = []
    lat = mapa.LAT_MAX - step / 2
    while lat > mapa.LAT_MIN:
        lon = -180 + step / 2
        while lon < 180:
            if any(mapa._inside(lon, lat, p) for p in mapa._POLYS): pts.append([round(lon, 1), round(lat, 1)])
            lon += step
        lat -= step
    return pts

def build(missions, title, org, home=None):
    """missions = [{id, n, title, city, lon, lat, st('done'|'cur'|'todo'), act}]"""
    home = home or {"name": mapa.HOME[0], "lon": mapa.HOME[1], "lat": mapa.HOME[2]}
    data = json.dumps({"title": title, "org": org, "home": home, "missions": missions, "land": land_points()}, ensure_ascii=False)
    return TEMPLATE.replace("/*DATA*/null", data)

TEMPLATE = r'''<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GrowthHacking 3.0 · Planeta y mapa de misiones</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#05080f;color:#dfe9ff;font:15px/1.4 system-ui,sans-serif}
header{padding:12px 14px;border-bottom:1px solid #16315a;background:#08111f}h1{margin:0;font-size:18px;color:#7fd1ff}small{color:#7d93b8}
.bar{display:flex;gap:8px;flex-wrap:wrap;padding:10px 14px}button{background:#0d2140;color:#cfe6ff;border:1px solid #1f4a86;border-radius:8px;padding:8px 12px;font-size:14px}
button.on{background:#1f6fe0;color:#fff}canvas{display:block;width:100%;touch-action:none;background:radial-gradient(circle at 50% 40%,#0a1730,#05080f)}
.legend{padding:6px 14px;color:#9fb4d8;font-size:13px}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 4px 0 10px}
#list{padding:0 14px 30px;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:8px}
.m{background:#0a1730;border:1px solid #16315a;border-radius:10px;padding:9px 11px;cursor:pointer}.m b{color:#fff}.m small{display:block}
.m.done{border-color:#1f9d55}.m.cur{border-color:#f2c744;box-shadow:0 0 12px #f2c74455}#tip{position:fixed;pointer-events:none;background:#000c;border:1px solid #2a5ca8;border-radius:8px;padding:6px 9px;font-size:13px;display:none;max-width:240px}
#feed{padding:5px 14px;background:#060b16;border-bottom:1px solid #16315a;font:12px/1.4 ui-monospace,monospace;color:#6fae8f;white-space:nowrap;overflow:hidden}
#feed span{opacity:0;animation:feedin .4s forwards}@keyframes feedin{to{opacity:1}}
</style></head><body>
<header><h1 id="t"></h1><small id="o"></small></header>
<div id="feed">· señales de laboratorio (ficticias) ·</div>
<div class="bar"><button id="bg" class="on">🌍 Planeta</button><button id="bf">🗺 Mapa plano</button><button id="bs">⏸ Girar</button><button id="bc">★ Ir a la siguiente</button></div>
<div class="legend"><span class="dot" style="background:#35d07f"></span>hecha<span class="dot" style="background:#f2c744"></span>siguiente<span class="dot" style="background:#7aa2ff"></span>pendiente<span class="dot" style="background:#ff5d73"></span>tú (inicio)</div>
<canvas id="c"></canvas><div id="list"></div><div id="tip"></div>
<script>
const D=/*DATA*/null;const $=id=>document.getElementById(id);$('t').textContent='🌍 '+D.title;$('o').textContent=D.org;
const cv=$('c'),cx=cv.getContext('2d'),tip=$('tip');let mode='globe',spin=true,lon0=D.home.lon,lat0=18,drag=null,sel=null,hit=[],T=0;
const COL={done:'#35d07f',cur:'#f2c744',todo:'#7aa2ff'},rad=x=>x*Math.PI/180;
function size(){const w=Math.min(innerWidth,1100);cv.width=w*devicePixelRatio;cv.height=(mode==='globe'?Math.min(w,innerHeight*0.7):w*0.5)*devicePixelRatio;cv.style.height=cv.height/devicePixelRatio+'px'}
function proj(lon,lat,R,cx0,cy0){const p=rad(lat),l=rad(lon-lon0),p0=rad(lat0);const c=Math.sin(p0)*Math.sin(p)+Math.cos(p0)*Math.cos(p)*Math.cos(l);
 return{x:cx0+R*Math.cos(p)*Math.sin(l),y:cy0-R*(Math.cos(p0)*Math.sin(p)-Math.sin(p0)*Math.cos(p)*Math.cos(l)),v:c>0}}
function arc(a,b,n){const A=[rad(a.lon),rad(a.lat)],B=[rad(b.lon),rad(b.lat)],v=(l,p)=>[Math.cos(p)*Math.cos(l),Math.cos(p)*Math.sin(l),Math.sin(p)];
 const u=v(...A),w=v(...B);const d=Math.acos(Math.max(-1,Math.min(1,u[0]*w[0]+u[1]*w[1]+u[2]*w[2])))||1e-6;const out=[];
 for(let i=0;i<=n;i++){const t=i/n,s1=Math.sin((1-t)*d)/Math.sin(d),s2=Math.sin(t*d)/Math.sin(d);const q=[s1*u[0]+s2*w[0],s1*u[1]+s2*w[1],s1*u[2]+s2*w[2]];
  out.push({lon:Math.atan2(q[1],q[0])*180/Math.PI,lat:Math.asin(q[2])*180/Math.PI})}return out}
const cur=D.missions.find(m=>m.st==='cur');
function marker(p,m,r,pulse){cx.beginPath();cx.fillStyle=COL[m.st];cx.arc(p.x,p.y,r,0,7);cx.fill();
 if(m.st==='cur'){cx.strokeStyle='#f2c744';cx.lineWidth=2;cx.beginPath();cx.arc(p.x,p.y,r+3+pulse*5,0,7);cx.globalAlpha=1-pulse;cx.stroke();cx.globalAlpha=1}
 cx.fillStyle='#04101f';cx.font='bold '+Math.round(r*1.2)+'px sans-serif';cx.textAlign='center';cx.textBaseline='middle';cx.fillText(m.n,p.x,p.y+0.5);hit.push({x:p.x,y:p.y,r:r+4,m})}
function draw(){const W=cv.width,H=cv.height;cx.clearRect(0,0,W,H);hit=[];const pulse=(T%60)/60,dpr=devicePixelRatio;
 if(mode==='globe'){const R=Math.min(W,H)*0.44,x0=W/2,y0=H/2;const g=cx.createRadialGradient(x0-R*.3,y0-R*.3,R*.1,x0,y0,R);g.addColorStop(0,'#14336b');g.addColorStop(1,'#071428');
  cx.beginPath();cx.arc(x0,y0,R,0,7);cx.fillStyle=g;cx.fill();cx.strokeStyle='#2a5ca8';cx.lineWidth=2;cx.stroke();
  cx.fillStyle='#3d8f6a';for(const[lo,la]of D.land){const p=proj(lo,la,R,x0,y0);if(p.v)cx.fillRect(p.x-1.2*dpr,p.y-1.2*dpr,2.4*dpr,2.4*dpr)}
  if(cur){cx.strokeStyle='#f2c74499';cx.lineWidth=2*dpr;cx.beginPath();let on=false;for(const q of arc(D.home,cur,60)){const p=proj(q.lon,q.lat,R,x0,y0);if(p.v){on?cx.lineTo(p.x,p.y):cx.moveTo(p.x,p.y);on=true}else on=false}cx.stroke()}
  const hp=proj(D.home.lon,D.home.lat,R,x0,y0);if(hp.v){cx.fillStyle='#ff5d73';cx.beginPath();cx.arc(hp.x,hp.y,5*dpr,0,7);cx.fill()}
  for(const m of D.missions){const p=proj(m.lon,m.lat,R,x0,y0);if(p.v)marker(p,m,10*dpr,pulse)}}
 else{const w=W-20*dpr,h=H-20*dpr,fx=lo=>10*dpr+(lo+180)/360*w,fy=la=>10*dpr+(80-la)/136*h;cx.strokeStyle='#16315a';cx.strokeRect(10*dpr,10*dpr,w,h);
  cx.fillStyle='#3d8f6a';for(const[lo,la]of D.land)cx.fillRect(fx(lo)-1.5*dpr,fy(la)-1.5*dpr,3*dpr,3*dpr);
  if(cur){cx.strokeStyle='#f2c74499';cx.lineWidth=2*dpr;cx.beginPath();cx.moveTo(fx(D.home.lon),fy(D.home.lat));cx.quadraticCurveTo((fx(D.home.lon)+fx(cur.lon))/2,Math.min(fy(D.home.lat),fy(cur.lat))-h*.25,fx(cur.lon),fy(cur.lat));cx.stroke()}
  cx.fillStyle='#ff5d73';cx.beginPath();cx.arc(fx(D.home.lon),fy(D.home.lat),5*dpr,0,7);cx.fill();for(const m of D.missions)marker({x:fx(m.lon),y:fy(m.lat)},m,10*dpr,pulse)}
 if(sel){const h=hit.find(h=>h.m===sel);if(h){cx.strokeStyle='#fff';cx.lineWidth=2*dpr;cx.beginPath();cx.arc(h.x,h.y,h.r+4*dpr,0,7);cx.stroke()}}}
function loop(){T++;if(mode==='globe'&&spin&&!drag)lon0+=0.25;draw();requestAnimationFrame(loop)}
function focus(m){sel=m;if(mode==='globe'){lon0=m.lon;lat0=Math.max(-50,Math.min(60,m.lat))}document.querySelectorAll('.m').forEach(e=>e.style.outline=e.dataset.i==m.id?'2px solid #fff':'none')}
$('list').innerHTML=D.missions.map(m=>`<div class="m ${m.st}" data-i="${m.id}"><b>${m.st==='done'?'✔':m.st==='cur'?'★':'○'} ${m.n}. ${m.title}</b><small>Nivel ${m.id} · ${m.city} · acto ${m.act}</small></div>`).join('');
document.querySelectorAll('.m').forEach(e=>e.onclick=()=>{focus(D.missions.find(m=>m.id==e.dataset.i));scrollTo({top:0,behavior:'smooth'})});
$('bg').onclick=()=>{mode='globe';$('bg').className='on';$('bf').className='';size()};$('bf').onclick=()=>{mode='flat';$('bf').className='on';$('bg').className='';size()};
$('bs').onclick=()=>{spin=!spin;$('bs').textContent=spin?'⏸ Girar':'▶ Girar'};$('bc').onclick=()=>{if(cur)focus(cur)};
cv.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY};cv.setPointerCapture(e.pointerId)};
cv.onpointermove=e=>{const r=cv.getBoundingClientRect(),k=cv.width/r.width,px=(e.clientX-r.left)*k,py=(e.clientY-r.top)*k;
 if(drag&&mode==='globe'){lon0-=(e.clientX-drag.x)*0.4;lat0=Math.max(-70,Math.min(70,lat0+(e.clientY-drag.y)*0.3));drag={x:e.clientX,y:e.clientY}}
 const h=hit.find(h=>Math.hypot(h.x-px,h.y-py)<h.r);if(h){tip.style.display='block';tip.style.left=e.clientX+12+'px';tip.style.top=e.clientY+12+'px';tip.innerHTML='<b>'+h.m.n+'. '+h.m.title+'</b><br>'+h.m.city+' · nivel '+h.m.id}else tip.style.display='none'};
cv.onpointerup=e=>{if(drag){const r=cv.getBoundingClientRect(),k=cv.width/r.width,h=hit.find(h=>Math.hypot(h.x-(e.clientX-r.left)*k,h.y-(e.clientY-r.top)*k)<h.r);if(h)focus(h.m)}drag=null};
addEventListener('resize',size);size();if(cur)focus(cur);loop();
// feed de señales ficticias (Wi-Fi, Bluetooth, SDR, Tor/.onion, I2P/.i2p): solo decorativo, laboratorio
const FEED=['📡 Wi-Fi: AP «CamaraVieja» visto, cifrado WEP','🔷 Bluetooth: dispositivo visible sin emparejar detectado',
 '📶 SDR 433.92 MHz: ráfaga capturada (laboratorio)','🧅 Tor: circuito confirmado, nodo de salida activo',
 '🧄 I2P: túnel garlic establecido con un eepsite .i2p','🔒 recordatorio: todo lo anterior es ficticio y solo para el laboratorio'];
let fi=0;const fd=$('feed');function tickFeed(){fd.innerHTML='<span>'+FEED[fi%FEED.length]+'</span>';fi++}
tickFeed();setInterval(tickFeed,3200);
</script></body></html>'''
