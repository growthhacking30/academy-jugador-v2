# -*- coding: utf-8 -*-
"""Dashboard único: une Mapa de misiones, Perfil/constancias, Cerebro de aprendizaje, PC y Celular (emulados)
y, si hay árbitro conectado, la Comunidad del árbitro, todo en pestañas dentro de UNA sola página. No reemplaza
los HTML que ya genera cada módulo (mapa_html.py, constancia.py, cerebro.py): los envuelve, cada uno en su pestaña."""
import json as _json
import html as _html


def _esc(s): return _html.escape(str(s), quote=False)


def pc_tab(lines):
    """Pestaña 💻 PC: una terminal emulada (con efecto de tecleo) mostrando `lines` (lista de str)."""
    body = "\n".join(_esc(l) for l in (lines or ["Sin datos todavía."]))
    html = ('<div class="term"><div class="termbar"><span class="dot r"></span><span class="dot y"></span>'
            '<span class="dot g"></span><span class="termtitle">hacker@growthhacking:~$</span></div>'
            f'<pre class="termbody" data-type="1">{body}</pre></div>')
    return {"icon": "💻", "label": "PC", "html": html}


def phone_tab(sms, calls):
    """Pestaña 📱 Celular: SMS y llamadas recientes. sms: lista de {from,text}; calls: lista de {name,dur,state}."""
    sms = sms or []; calls = calls or []
    sms_html = "".join(f'<div class="msg"><b>{_esc(m.get("from", "?"))}</b><span>{_esc(m.get("text", ""))}</span></div>' for m in sms[-8:]) \
        or '<div class="muted">Sin mensajes.</div>'
    calls_html = "".join(f'<div class="call"><b>{_esc(c.get("name", "?"))}</b><span>{_esc(c.get("dur", ""))}</span></div>' for c in calls[-6:]) \
        or '<div class="muted">Sin llamadas.</div>'
    html = ('<div class="phonewrap"><div class="phone"><div class="notch"></div><div class="screen">'
            '<div class="statusbar"><span>●●●</span><span>📶 🔋</span></div>'
            '<div class="appgrid"><span>📞</span><span>💬</span><span>🧭</span><span>⚙️</span></div>'
            f'<div class="sect">💬 Mensajes</div>{sms_html}'
            f'<div class="sect">📞 Llamadas</div>{calls_html}'
            '</div></div></div>')
    return {"icon": "📱", "label": "Celular", "html": html}

TPL = r"""<!doctype html><html lang="es"><meta charset="utf-8"><title>__TITLE__</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#0a0e14;--p:#111826;--l:#1d2a3d;--t:#cfe3ff;--m:#6b7f99;--g:#39ff88;--y:#ffd24a;--pu:#b388ff}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--t);font:14px system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{display:flex;align-items:center;gap:10px;padding:10px 14px;border-bottom:1px solid var(--l);background:var(--p);flex-wrap:wrap}
header b{color:var(--g);letter-spacing:.04em}header span{color:var(--m);font-size:12px}
nav{display:flex;gap:6px;padding:8px 10px;background:var(--p);border-bottom:1px solid var(--l);overflow-x:auto;-webkit-overflow-scrolling:touch}
nav button{background:transparent;border:1px solid var(--l);color:var(--t);padding:8px 14px;border-radius:20px;font:inherit;font-size:13px;cursor:pointer;white-space:nowrap;flex:none}
nav button.on{background:var(--g);color:#06230f;border-color:var(--g);font-weight:700}
.wrap{position:relative;height:calc(100% - 94px)}
iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:#fff;display:none}
iframe.on{display:block}
.empty{position:absolute;inset:0;display:none;align-items:center;justify-content:center;flex-direction:column;gap:10px;color:var(--m);padding:24px;text-align:center;font-size:14px}
.empty.on{display:flex}.empty b{color:var(--t)}
.pane{position:absolute;inset:0;overflow:auto;display:none;padding:18px}
.pane.on{display:block}
.term{background:#05070b;border:1px solid var(--l);border-radius:10px;max-width:720px;margin:0 auto;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.4)}
.termbar{display:flex;align-items:center;gap:6px;padding:8px 10px;background:var(--p)}
.dot{width:10px;height:10px;border-radius:50%;display:inline-block}.dot.r{background:#ff5f56}.dot.y{background:#ffbd2e}.dot.g{background:#27c93f}
.termtitle{margin-left:8px;color:var(--m);font-size:12px}
.termbody{margin:0;padding:16px;color:var(--g);font:13px ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;min-height:220px}
.phonewrap{display:flex;justify-content:center;padding:6px}
.phone{width:280px;background:#000;border-radius:34px;padding:10px;box-shadow:0 10px 30px rgba(0,0,0,.5)}
.notch{width:90px;height:16px;background:#000;border-radius:0 0 12px 12px;margin:0 auto 4px}
.screen{background:var(--bg);border-radius:24px;padding:14px;color:var(--t);min-height:420px}
.statusbar{display:flex;justify-content:space-between;font-size:11px;color:var(--m);margin-bottom:10px}
.appgrid{display:flex;gap:14px;font-size:20px;margin-bottom:14px}
.sect{color:var(--m);font-size:11px;letter-spacing:.08em;text-transform:uppercase;margin:12px 0 6px}
.msg,.call{background:var(--p);border:1px solid var(--l);border-radius:8px;padding:8px 10px;margin-bottom:6px;font-size:12px}
.msg b,.call b{display:block;color:var(--t);font-size:12px}
.msg span,.call span{color:var(--m)}
.muted{color:var(--m);font-size:12px}
</style>
<header><b>▌__SHORT__</b><span>__PLAYER__ · __RANK__ · __POINTS__ pts</span></header>
<nav id="nav"></nav>
<div class="wrap" id="wrap"></div>
<script>
const TABS=__TABS__;
const nav=document.getElementById('nav'),wrap=document.getElementById('wrap');
TABS.forEach((tab,i)=>{
  const b=document.createElement('button');b.textContent=tab.icon+' '+tab.label;b.onclick=()=>show(i);nav.appendChild(b);
  let el;
  if(tab.html){el=document.createElement('div');el.className='pane';el.innerHTML=tab.html}
  else if(tab.url){el=document.createElement('iframe');el.loading='lazy';el.src=tab.url}
  else{el=document.createElement('div');el.className='empty';el.innerHTML='<b>'+tab.icon+' '+tab.label+'</b><div>'+(tab.empty||'No disponible todavía.')+'</div>'}
  wrap.appendChild(el);
});
function show(i){
  [...nav.children].forEach((b,j)=>b.classList.toggle('on',j===i));
  [...wrap.children].forEach((e,j)=>e.classList.toggle('on',j===i));
}
show(0);
document.querySelectorAll('.termbody[data-type]').forEach(pre=>{
  const full=pre.textContent; pre.textContent='';
  let i=0;(function step(){if(i<=full.length){pre.textContent=full.slice(0,i)+'▌';i+=2;setTimeout(step,12)}else{pre.textContent=full}})();
});
</script></html>"""


def build(ctx):
    """ctx: {title, short, player, rank, points, tabs:[{icon, label, url|None, empty}]}. Devuelve el HTML completo."""
    html = (TPL.replace("__TITLE__", str(ctx.get("title", "Dashboard")))
                .replace("__SHORT__", str(ctx.get("short", "")))
                .replace("__PLAYER__", str(ctx.get("player", "")))
                .replace("__RANK__", str(ctx.get("rank", "")))
                .replace("__POINTS__", str(ctx.get("points", 0)))
                .replace("__TABS__", _json.dumps(ctx.get("tabs", []), ensure_ascii=False)))
    return html
