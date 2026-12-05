"""
Backend de máquinas del laboratorio.

  modo "sim"  (por defecto): todo es la VM simulada de vm.py. No sale ningún paquete.
  modo "real": además puedes enlazar TUS PROPIAS máquinas de laboratorio (VMs, Raspberry,
               contenedores) y la consola del nivel ejecuta los comandos de verdad vía SSH.

Configuración: lab_config.json (ver lab_config.example.json). Solo se permiten hosts que
declares tú en "hosts" Y que además estén dentro de "allow_cidrs". Cualquier otro destino
sigue bloqueado con el mensaje del laboratorio. Autenticación solo por clave SSH.
"""
import ipaddress, json, os, shlex, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
import rutas as RT
CONFIG_FILE = os.path.join(RT.DATOS, "lab_config.json")
BLOCK_MSG = "[LAB] Destino fuera del laboratorio autorizado: bloqueado."

def load_config():
    try: cfg = json.load(open(CONFIG_FILE))
    except Exception: cfg = {}
    return {"mode": cfg.get("mode", "sim"), "allow_cidrs": cfg.get("allow_cidrs", []),
            "hosts": cfg.get("hosts", {}), "timeout": int(cfg.get("timeout", 15))}

CFG = load_config()

def real_enabled(): return CFG["mode"] == "real" and bool(CFG["hosts"])

def _allowed_ip(addr):
    try: ip = ipaddress.ip_address(addr)
    except ValueError: return False
    if ip.is_loopback or ip.is_multicast or ip.is_unspecified: return False
    return any(ip in ipaddress.ip_network(c, strict=False) for c in CFG["allow_cidrs"])

def resolve_real(name):
    """Devuelve la definición de la máquina real autorizada, o None."""
    if not real_enabled(): return None
    h = CFG["hosts"].get(name) or next((v for v in CFG["hosts"].values() if v.get("addr") == name), None)
    if not h or not _allowed_ip(h.get("addr", "")): return None
    return h

class RealShell:
    """Misma interfaz mínima que VM (host, user, cwd_display, run, home, delay, hist)."""
    real = True
    def __init__(self, name, spec, user=None):
        self.name, self.spec = name, spec
        self.host = name; self.user = user or spec.get("user", "student")
        self.cwd = "~"; self.home = "~"; self.delay = 0.0; self.hist = []
        self.flag_id = spec.get("flag_id")
    def cwd_display(self): return self.cwd
    def run(self, line, cwd=None):
        line = line.strip()
        if line.startswith("cd") and (len(line) == 2 or line[2] == " "):
            tgt = line[2:].strip() or "~"
            out = self._ssh(f"cd {self.cwd if self.cwd != '~' else '~'} 2>/dev/null; cd {shlex.quote(tgt) if tgt != '~' else '~'} && pwd")
            if out and out[0].startswith("/"): self.cwd = out[0]; return []
            return out
        base = "" if self.cwd == "~" else f"cd {shlex.quote(self.cwd)} && "
        return self._ssh(base + line)
    def _ssh(self, remote):
        s = self.spec
        cmd = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", f"ConnectTimeout={CFG['timeout']}",
               "-p", str(s.get("port", 22))]
        if s.get("key"): cmd += ["-i", os.path.expanduser(s["key"])]
        cmd += [f"{self.user}@{s['addr']}", remote]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=CFG["timeout"] + 5)
            txt = (r.stdout + r.stderr).splitlines()
        except subprocess.TimeoutExpired: txt = ["ssh: tiempo de espera agotado"]
        except FileNotFoundError: txt = ["ssh: cliente OpenSSH no instalado (pkg install openssh / apt install openssh-client)"]
        return txt[:200]
