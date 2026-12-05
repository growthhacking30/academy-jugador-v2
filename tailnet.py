# -*- coding: utf-8 -*-
"""Nodos de Tailscale guardados en el dispositivo (datos/tailscale.json) y su estado ● activo / ○ inactivo.
Sin dependencias: usa sockets y, si existe, el comando `tailscale status --json`. También guarda el secreto del dispositivo
(claves/device.key) que identifica a este jugador ante el árbitro para que nadie use su nombre."""
import os, json, socket, time, secrets, subprocess, shutil, threading
import rutas as RT

FILE = os.path.join(RT.DATOS, "tailscale.json") if hasattr(RT, "DATOS") else os.path.join(os.path.dirname(os.path.abspath(__file__)), "tailscale.json")
SECRET_FILE = os.path.join(RT.CLAVES, "device.key")

def device_secret():
    try:
        if os.path.exists(SECRET_FILE):
            k = open(SECRET_FILE, encoding="utf-8").read().strip()
            if len(k) >= 16: return k
    except Exception: pass
    k = secrets.token_hex(16)
    try:
        os.makedirs(os.path.dirname(SECRET_FILE), exist_ok=True)
        with open(SECRET_FILE, "w", encoding="utf-8") as f: f.write(k + "\n")
        os.chmod(SECRET_FILE, 0o600)
    except Exception: pass
    return k

def load():
    try: d = json.load(open(FILE, encoding="utf-8")); return d if isinstance(d, list) else []
    except Exception: return []

def save(nodes):
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        tmp = FILE + ".tmp"; json.dump(nodes, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); os.replace(tmp, FILE)
    except Exception: pass

def add(host, port=9999, name="", kind="arbitro"):
    """Guarda (o actualiza) un nodo. Devuelve la lista."""
    host = (host or "").strip()
    if not host: return load()
    nodes = load()
    for n in nodes:
        if n["host"].lower() == host.lower() and int(n.get("port", 9999)) == int(port):
            if name: n["name"] = name
            n["kind"] = kind or n.get("kind", "arbitro"); save(nodes); return nodes
    nodes.append({"name": name or host, "host": host, "port": int(port), "kind": kind, "added": int(time.time()), "last_ok": 0, "last_check": 0, "active": None})
    save(nodes); return nodes

def remove(i):
    nodes = load()
    if 0 <= i < len(nodes): nodes.pop(i); save(nodes)
    return nodes

def ping(host, port, timeout=2.5):
    """True si el puerto TCP responde."""
    try: socket.create_connection((host, int(port)), timeout=timeout).close(); return True
    except Exception: return False

def refresh(timeout=2.5):
    """Comprueba todos los nodos en paralelo (hilos, sin procesos nuevos) y guarda el resultado."""
    nodes = load(); res = {}
    def w(i, n): res[i] = ping(n["host"], n.get("port", 9999), timeout)
    th = [threading.Thread(target=w, args=(i, n), daemon=True) for i, n in enumerate(nodes)]
    for t in th: t.start()
    for t in th: t.join(timeout + 1)
    now = int(time.time())
    for i, n in enumerate(nodes):
        n["active"] = bool(res.get(i)); n["last_check"] = now
        if n["active"]: n["last_ok"] = now
    save(nodes); return nodes

def mark_ok(host, port):
    nodes = load(); now = int(time.time())
    for n in nodes:
        if n["host"].lower() == host.lower() and int(n.get("port", 9999)) == int(port): n["last_ok"] = n["last_check"] = now; n["active"] = True
    save(nodes)

def cli_peers():
    """Compañeros de tu tailnet según la app/comando `tailscale` (si está instalado): [{name, ip, online}]."""
    exe = shutil.which("tailscale")
    if not exe: return None
    try:
        out = subprocess.run([exe, "status", "--json"], capture_output=True, text=True, timeout=5).stdout
        d = json.loads(out); peers = []
        me = d.get("Self") or {}
        if me: peers.append({"name": (me.get("HostName") or "yo") + " (este equipo)", "ip": (me.get("TailscaleIPs") or [""])[0], "online": bool(me.get("Online", True))})
        for p in (d.get("Peer") or {}).values():
            peers.append({"name": p.get("HostName", "?"), "ip": (p.get("TailscaleIPs") or [""])[0], "online": bool(p.get("Online"))})
        return peers
    except Exception: return None

def ago(ts):
    if not ts: return "nunca"
    d = int(time.time() - ts)
    return "hace %ds" % d if d < 90 else "hace %dmin" % (d // 60) if d < 5400 else "hace %dh" % (d // 3600) if d < 172800 else "hace %dd" % (d // 86400)
