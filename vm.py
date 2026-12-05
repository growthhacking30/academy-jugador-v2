# -*- coding: utf-8 -*-
"""
Máquina virtual del laboratorio: sistema de archivos en memoria, shell con tuberías y una red ficticia.
Solo existe la red 10.13.37.0/24: todo lo demás está bloqueado a propósito (el alcance importa).
"""
import re, shlex, random, posixpath, hashlib, base64
from datetime import datetime

LAB_PASSWORD = "academy"
LAB_HOSTS = {
    "10.13.37.1":  dict(name="gateway.lab", ttl=64, rtt=0.31,
                        ports=[(53, "domain", "dnsmasq 2.89"), (80, "http", "lighttpd 1.4.71")]),
    "10.13.37.10": dict(name="admin01.lab", ttl=64, rtt=0.52, ports=[(22, "ssh", "OpenSSH 9.6p1 Ubuntu (protocol 2.0)")]),
    "10.13.37.15": dict(name="web01.lab", ttl=64, rtt=0.44,
                        ports=[(22, "ssh", "OpenSSH 5.3 (protocol 2.0)"), (80, "http", "Apache httpd 2.4.58 ((Debian))"),
                               (3306, "mysql", "MySQL 8.0.35")]),
}
ALIASES = {"web01": "10.13.37.15", "web01.lab": "10.13.37.15", "lab.academy.local": "10.13.37.15",
           "admin01": "10.13.37.10", "admin01.lab": "10.13.37.10", "gateway": "10.13.37.1", "gateway.lab": "10.13.37.1"}
BLOCK = "[LAB] Destino fuera del laboratorio: bloqueado. Esta red solo permite 10.13.37.0/24 (siempre con autorización)."


def lab_ip(t):
    t = t.strip().rstrip('.')
    return t if t in LAB_HOSTS else ALIASES.get(t)


# ───────────── contenido de archivos ─────────────
def _auth_log():
    out = []
    for i in range(46):
        s = 1 + i * 3
        out.append(f"Nov 17 03:{12 + s // 60:02d}:{s % 60:02d} web01 sshd[{1834 + i}]: Failed password for "
                   f"{'root' if i % 3 else 'admin'} from 203.0.113.77 port {51234 + i * 2} ssh2")
    out.insert(20, "Nov 17 03:13:09 web01 sshd[1850]: Failed password for deploy from 10.13.37.10 port 44100 ssh2")
    out.append("Nov 17 03:14:40 web01 sshd[1902]: Accepted publickey for deploy from 10.13.37.10 port 44122 ssh2")
    out.append("Nov 17 03:20:11 web01 useradd[2210]: new user: name=support, UID=1002, GID=1002, home=/home/support, shell=/bin/bash")
    return "\n".join(out) + "\n"


def _access_log():
    r = random.Random(7); paths = ["/admin", "/backup.zip", "/.git/config", "/phpmyadmin", "/old", "/test", "/api/v1/users", "/server-status",
                                   "/login.php", "/wp-admin", "/db.sql", "/uploads"]
    rows = []
    for i in range(412):
        rows.append(f'203.0.113.77 - - [17/Nov/2026:03:{22 + i // 90:02d}:{i % 60:02d} +0000] "GET {r.choice(paths)}{i} HTTP/1.1" 404 153')
    for i in range(37):
        rows.append(f'10.13.37.{r.choice([10, 20, 30])} - - [17/Nov/2026:03:{10 + i % 12:02d}:{(i * 7) % 60:02d} +0000] "GET /index.html HTTP/1.1" 200 10875')
    for i in range(5):
        rows.append(f'10.13.37.10 - - [17/Nov/2026:03:0{i}:11 +0000] "GET /blog HTTP/1.1" 301 238')
    r.shuffle(rows)
    return "\n".join(rows) + "\n"


NOTAS = ("# Notas del laboratorio\n- Red del lab: 10.13.37.0/24\n"
         "- Objetivo: aprender a PROTEGER entendiendo cómo se descubre una exposición.\n"
         "- Siguiente: comprobar conectividad (nivel 2).\n"
         f"- Auditoría autorizada: acceso SSH a web01 (usuario de laboratorio) · clave: {LAB_PASSWORD}\n")

LOGIN_PY = "\n".join([
    "import sqlite3", "", "def conectar():", '    return sqlite3.connect("app.db")', "", "def login(name, pw):",
    "    db = conectar()", "    cur = db.cursor()", "    # TODO: revisar seguridad", "    if not name or not pw:",
    "        return False", "", "    # consulta de usuario",
    "    query = \"SELECT * FROM users WHERE name='\" + name + \"' AND pass='\" + pw + \"'\"",
    "    cur.execute(query)", "    return cur.fetchone() is not None", ""])

FILE_CONTENT = {
    "notas.txt": NOTAS,
    "informe.txt": "Informe en borrador\n- Hallazgos: pendiente\n- Severidad (CVSS): pendiente\n",
    "backup.sh": "#!/bin/bash\ntar czf /tmp/backup.tgz /var/www/html\n",
    "config.ini": "[db]\nhost = 127.0.0.1\nuser = app\n",
    "config.py": '# Configuración de la app\nDB_USER = "app"\nDB_PASSWORD = "Sup3rS3creta!"\nDEBUG = True\n',
    "app.py": "from flask import Flask\napp = Flask(__name__)\n\n@app.route('/')\ndef index():\n    return 'Hola'\n",
    "login.py": LOGIN_PY,
    "sshd_config": "# sshd_config (extracto)\nPort 22\nPermitRootLogin yes\nPasswordAuthentication yes\nPubkeyAuthentication yes\nUsePAM yes\n",
    "roe.txt": ("REGLAS DE ENFRENTAMIENTO · Cliente: Tienda Demo S.A.\nAlcance: 10.13.37.15 (web01)\n"
                "Fuera de alcance: 10.13.37.1 (gateway), sistemas de terceros\nVentana: sábado 02:00–05:00\n"
                "Contacto de emergencia: seguridad@tienda-demo.example\n"),
    "auth.log": _auth_log(), "access.log": _access_log(),
    "kali-lab.iso": "\x00BIN", "evidencia.img": "\x00BIN",
}
BINARIES = {"kali-lab.iso", "evidencia.img"}


def split_pipes(line):
    parts, cur, q = [], "", None
    for ch in line:
        if q:
            cur += ch; q = None if ch == q else q
        elif ch in "'\"":
            q = ch; cur += ch
        elif ch == "|":
            parts.append(cur); cur = ""
        else: cur += ch
    parts.append(cur)
    return parts


def _perm(mode):
    return "".join(("r" if d & 4 else "-") + ("w" if d & 2 else "-") + ("x" if d & 1 else "-") for d in (int(c) for c in mode))


class VM:
    def __init__(self, role, level_files, user="hacker"):
        self.role = role; self.host = "parrot" if role == "parrot" else "web01"; self.user = user
        self.home = f"/home/{user}"; self.cwd = self.home; self.fs = {}; self.perm = {}; self.hist = []
        self.delay = None; self._nonl = False; self.rules = {22: "ALLOW", 80: "ALLOW", 3306: "ALLOW"}
        self._build(level_files)

    # ───── sistema de archivos ─────
    def _d(self, p):
        while p and p != "/": self.fs.setdefault(p, None); p = posixpath.dirname(p)
        self.fs["/"] = None
    def _w(self, p, t): self._d(posixpath.dirname(p)); self.fs[p] = t
    def path(self, p):
        if p.startswith("~"): p = self.home + p[1:]
        return posixpath.normpath(p if p.startswith("/") else posixpath.join(self.cwd, p))
    def children(self, d):
        return sorted({posixpath.basename(k) for k in self.fs if k != "/" and posixpath.dirname(k) == d})
    def cwd_display(self):
        return "~" + self.cwd[len(self.home):] if self.cwd.startswith(self.home) else self.cwd

    def _build(self, files):
        h = self.home
        for d in (h, "/tmp", "/etc", "/var/log", "/usr/bin"): self._d(d)
        self._w("/etc/hostname", self.host + "\n")
        self._w("/etc/os-release", ('PRETTY_NAME="Parrot Security 6.0"\nID=parrot\n' if self.role == "parrot" else 'PRETTY_NAME="Debian GNU/Linux 12 (bookworm)"\nID=debian\n'))
        self._w("/etc/hosts", "127.0.0.1 localhost\n10.13.37.15 web01.lab lab.academy.local\n10.13.37.1 gateway.lab\n10.13.37.10 admin01.lab\n")
        self._w("/etc/passwd", f"root:x:0:0:root:/root:/bin/bash\nwww-data:x:33:33:www-data:/var/www:/usr/sbin/nologin\n{self.user}:x:1000:1000::{h}:/bin/bash\n")
        if self.role == "parrot":
            self._d(h + "/scripts")
            for n in files:
                if n == "scripts": continue
                self._w(f"{h}/{n}", FILE_CONTENT.get(n, ""))
            self.perm[f"{h}/config.ini"] = "-rw-rw-rw-"; self.perm[f"{h}/backup.sh"] = "-rwx------"
        else:
            self._w(h + "/notas.txt", "Servidor web01 · acceso de auditoría autorizado.\n")
            self._w("/var/www/html/index.html", "<html><body><h1>Tienda Demo</h1></body></html>\n")
            self._w("/var/log/auth.log", FILE_CONTENT["auth.log"]); self._w("/var/log/apache2/access.log", FILE_CONTENT["access.log"])
            self._w("/etc/ssh/sshd_config", FILE_CONTENT["sshd_config"])

    # ───── ejecución ─────
    def run(self, line, cwd=None):
        old = self.cwd
        if cwd: self.cwd = cwd
        try: return self._run(line)
        finally:
            if cwd: self.cwd = old

    def _run(self, line):
        data = None
        for seg in split_pipes(line):
            try: tok = shlex.split(seg)
            except ValueError: return ["bash: syntax error: unexpected end of file"]
            if not tok: continue
            red = next((i for i, t in enumerate(tok) if t in (">", ">>")), None)
            if red is not None and red + 1 < len(tok):
                r = self._cmd(tok[:red], data)
                if r is None: return None
                p = self.path(tok[red + 1]); txt = "\n".join(r) + ("\n" if r else "")
                self._w(p, (self.fs.get(p) or "") + txt if tok[red] == ">>" else txt); data = []; continue
            data = self._cmd(tok, data)
            if data is None: return None
        return data or []

    def _cmd(self, tok, stdin):
        f = getattr(self, "c_" + tok[0].replace("-", "_"), None)
        if f is None: return None
        r = f(tok[1:], stdin)
        if tok[0] != "echo": self._nonl = False
        return r

    def _src(self, args, stdin):
        if args:
            out = []
            for a in args:
                p = self.path(a); c = self.fs.get(p, "∅")
                if c == "∅": return None, f"{a}: No such file or directory"
                if c is None: return None, f"{a}: Is a directory"
                out += c.splitlines()
            return out, None
        return (stdin or []), None

    # ───── comandos básicos ─────
    def c_pwd(self, a, s): return [self.cwd]
    def c_whoami(self, a, s): return [self.user]
    def c_hostname(self, a, s): return [self.host]
    def c_id(self, a, s): return [f"uid=1000({self.user}) gid=1000({self.user}) groups=1000({self.user}),27(sudo)"]
    def c_uname(self, a, s): return [f"Linux {self.host} 6.5.0-parrot1-amd64 #1 SMP PREEMPT_DYNAMIC x86_64 GNU/Linux"]
    def c_date(self, a, s): return [datetime.now().strftime("%a %b %d %H:%M:%S UTC %Y")]
    def c_uptime(self, a, s): return [datetime.now().strftime(" %H:%M:%S") + " up 2 days,  4:11,  1 user,  load average: 0.08, 0.03, 0.01"]
    def c_history(self, a, s): return [f"{i:>5}  {h}" for i, h in enumerate(self.hist, 1)]
    def c_echo(self, a, s):
        nn = bool(a) and a[0] == "-n"; self._nonl = nn
        return [" ".join(a[1:] if nn else a)]
    def c_which(self, a, s): return [f"/usr/bin/{x}" for x in a if hasattr(self, "c_" + x)]
    def c_clear(self, a, s): return []
    def c_df(self, a, s):
        return ["Filesystem      Size  Used Avail Use% Mounted on", "/dev/sda1        40G   12G   26G  32% /", "tmpfs           2.0G     0  2.0G   0% /dev/shm"]
    def c_free(self, a, s):
        return ["               total        used        free      shared  buff/cache   available",
                "Mem:           3.8Gi       1.1Gi       1.9Gi        12Mi       0.8Gi       2.5Gi", "Swap:          1.0Gi          0B       1.0Gi"]
    def c_ps(self, a, s):
        base = ["USER         PID %CPU %MEM COMMAND", f"{self.user:<12} 1042  0.0  0.1 -bash"]
        if self.role == "web01":
            base += ["root          311  0.0  0.2 /usr/sbin/sshd -D", "www-data     812  0.1  0.6 /usr/sbin/apache2 -k start", "mysql        640  0.4  4.8 /usr/sbin/mysqld"]
        else: base += [f"{self.user:<12} 2210  0.3  1.2 python3 hackacademy.py"]
        return base
    def c_ip(self, a, s):
        ip = "10.13.37.20" if self.role == "parrot" else "10.13.37.15"
        return ["1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN", "    inet 127.0.0.1/8 scope host lo",
                "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP", f"    inet {ip}/24 brd 10.13.37.255 scope global eth0"]
    def c_ss(self, a, s):
        return ["Netid State  Recv-Q Send-Q Local Address:Port  Peer Address:Port", "tcp   LISTEN 0      128    0.0.0.0:22          0.0.0.0:*",
                "tcp   LISTEN 0      511    0.0.0.0:80          0.0.0.0:*", "tcp   LISTEN 0      80     127.0.0.1:3306      0.0.0.0:*",
                "udp   UNCONN 0      0      127.0.0.53%lo:53    0.0.0.0:*"]
    def c_pip(self, a, s):
        if a[:2] == ["list", "--outdated"]:
            return ["Package  Version Latest Type", "-------- ------- ------ -----", "flask    1.0.2   3.0.3  wheel", "requests 2.19.0  2.32.3 wheel", "pyyaml   3.13    6.0.2  wheel"]
        return None

    def c_cd(self, a, s):
        p = self.path(a[0] if a else "~")
        if p not in self.fs: return [f"bash: cd: {a[0]}: No such file or directory"]
        if self.fs[p] is not None: return [f"bash: cd: {a[0]}: Not a directory"]
        self.cwd = p; return []

    def c_ls(self, a, s):
        opts = "".join(x[1:] for x in a if x.startswith("-")); tg = [x for x in a if not x.startswith("-")]
        p = self.path(tg[0] if tg else ".");
        if p not in self.fs: return [f"ls: cannot access '{tg[0]}': No such file or directory"]
        if self.fs[p] is not None: names = [posixpath.basename(p)]; base = posixpath.dirname(p)
        else: names = self.children(p); base = p
        if "a" not in opts: names = [n for n in names if not n.startswith(".")]
        if "l" not in opts: return ["  ".join(names)] if names else []
        out = [f"total {max(4, 4 * len(names))}"]
        for n in names:
            fp = posixpath.join(base, n); c = self.fs.get(fp); isd = c is None
            perm = "drwxr-xr-x" if isd else self.perm.get(fp, "-rw-r--r--")
            own = "root" if fp.endswith("config.ini") else self.user
            out.append(f"{perm} {2 if isd else 1} {own:<7} {own:<7} {4096 if isd else len(c.encode()):>5} Nov 17 02:10 {n}")
        return out

    def c_cat(self, a, s):
        if not a: return list(s or [])
        out = []
        for x in a:
            if posixpath.basename(x) in BINARIES: out.append("(archivo binario: contenido omitido)"); continue
            r, e = self._src([x], None)
            out += [f"cat: {e}"] if e else r
        return out

    def _ht(self, a, s, tail):
        n = 10; files = []; i = 0
        while i < len(a):
            if a[i] == "-n" and i + 1 < len(a): n = int(a[i + 1]) if a[i + 1].isdigit() else 10; i += 2; continue
            if re.fullmatch(r"-\d+", a[i]): n = int(a[i][1:])
            else: files.append(a[i])
            i += 1
        r, e = self._src(files, s)
        return [f"{'tail' if tail else 'head'}: {e}"] if e else (r[-n:] if tail else r[:n])
    def c_head(self, a, s): return self._ht(a, s, False)
    def c_tail(self, a, s): return self._ht(a, s, True)

    def c_wc(self, a, s):
        l = "-l" in a; files = [x for x in a if not x.startswith("-")]
        r, e = self._src(files, s)
        if e: return [f"wc: {e}"]
        n = len(r)
        return [f"{n}" + (f" {files[0]}" if files else "")] if l else [f"{n} {sum(len(x.split()) for x in r)} {sum(len(x) + 1 for x in r)}" + (f" {files[0]}" if files else "")]

    def c_grep(self, a, s):
        opts = set(); args = []
        for x in a:
            if x.startswith("-") and len(x) > 1 and not args: opts |= set(x[1:])
            else: args.append(x)
        if not args: return ["Usage: grep [OPTION]... PATTERNS [FILE]..."]
        pat = args[0]; files = args[1:]
        try: rx = re.compile(pat if "E" in opts else re.escape(pat), re.I if "i" in opts else 0)
        except re.error: return [f"grep: invalid regular expression: {pat}"]
        srcs = []
        if "r" in opts and (not files or files == ["."]):
            base = self.cwd
            for k in sorted(self.fs):
                if k.startswith(base + "/") and isinstance(self.fs[k], str) and posixpath.basename(k) not in BINARIES:
                    srcs.append((posixpath.relpath(k, base), self.fs[k].splitlines()))
        elif files:
            for f in files:
                r, e = self._src([f], None)
                if e: return [f"grep: {e}"]
                srcs.append((f, r))
        else: srcs.append((None, s or []))
        pref = len(srcs) > 1 or "r" in opts; out = []
        for name, lines in srcs:
            hits = [(i, l) for i, l in enumerate(lines, 1) if bool(rx.search(l)) != ("v" in opts)]
            if "c" in opts: out.append((f"{name}:" if pref and name else "") + str(len(hits)))
            else:
                for i, l in hits: out.append((f"{name}:" if pref and name else "") + (f"{i}:" if "n" in opts else "") + l)
        return out

    def c_sort(self, a, s):
        opts = "".join(x[1:] for x in a if x.startswith("-")); files = [x for x in a if not x.startswith("-")]
        r, e = self._src(files, s)
        if e: return [f"sort: {e}"]
        key = (lambda l: (int(m.group()) if (m := re.match(r"\s*\d+", l)) else 0)) if "n" in opts else (lambda l: l)
        return sorted(r, key=key, reverse="r" in opts)

    def c_uniq(self, a, s):
        out = [];
        for l in (s or []):
            if out and out[-1][1] == l: out[-1][0] += 1
            else: out.append([1, l])
        return [f"{c:>7} {l}" for c, l in out] if "-c" in a else [l for _, l in out]

    def c_awk(self, a, s):
        prog = next((x for x in a if "print" in x), ""); files = [x for x in a if x != prog and not x.startswith("-")]
        m = re.fullmatch(r"\s*\{\s*print\s+\$(\d+)\s*\}\s*", prog)
        if not m: return ["awk: este laboratorio solo admite programas del tipo '{print $N}'"]
        r, e = self._src(files, s)
        if e: return [f"awk: {e}"]
        n = int(m.group(1)); return [(l.split()[n - 1] if len(l.split()) >= n else "") for l in r]

    def _hash(self, algo, a, s):
        if a:
            p = self.path(a[0]); c = self.fs.get(p)
            if c is None: return [f"{algo}sum: {a[0]}: No such file or directory"]
            return [f"{hashlib.new(algo, c.encode()).hexdigest()}  {a[0]}"]
        data = "\n".join(s or []) + ("" if self._nonl else "\n")
        return [f"{hashlib.new(algo, data.encode()).hexdigest()}  -"]
    def c_md5sum(self, a, s): return self._hash("md5", a, s)
    def c_sha1sum(self, a, s): return self._hash("sha1", a, s)
    def c_sha256sum(self, a, s): return self._hash("sha256", a, s)
    def c_base64(self, a, s):
        data = "\n".join(s or []) + ("" if self._nonl else "\n")
        return [base64.b64encode(data.encode()).decode()]

    def c_touch(self, a, s):
        for x in a:
            p = self.path(x)
            if p not in self.fs: self._w(p, "")
        return []
    def c_mkdir(self, a, s):
        for x in a: self._d(self.path(x))
        return []
    def c_rm(self, a, s):
        for x in [y for y in a if not y.startswith("-")]:
            p = self.path(x)
            if p in self.fs and self.fs[p] is not None: del self.fs[p]
            else: return [f"rm: cannot remove '{x}': No such file or directory"]
        return []
    def c_chmod(self, a, s):
        if len(a) < 2: return ["chmod: missing operand"]
        p = self.path(a[1])
        if p not in self.fs: return [f"chmod: cannot access '{a[1]}': No such file or directory"]
        if re.fullmatch(r"[0-7]{3}", a[0]): self.perm[p] = "-" + _perm(a[0])
        return []

    def c_sudo(self, a, s):
        if a[:1] == ["-l"]:
            return ["Matching Defaults entries for %s on %s:" % (self.user, self.host),
                    "    env_reset, mail_badpass, secure_path=/usr/local/sbin\\:/usr/local/bin\\:/usr/sbin\\:/usr/bin", "",
                    f"User {self.user} may run the following commands on {self.host}:", "    (ALL : ALL) ALL", "    (root) NOPASSWD: /usr/bin/vim"]
        return self._cmd(a, s) if a else ["usage: sudo -h | -K | -k | -V"]

    def c_ufw(self, a, s):
        if a[:1] == ["status"]:
            rows = ["Status: active", "", "To                         Action      From", "--                         ------      ----"]
            return rows + [f"{str(p) + '/tcp':<26} {act:<11} Anywhere" for p, act in sorted(self.rules.items())]
        m = re.fullmatch(r"(\d+)(/tcp)?", a[1]) if len(a) >= 2 else None
        if a and a[0] in ("deny", "allow") and m:
            self.rules[int(m.group(1))] = a[0].upper(); return ["Rule updated", "Rule updated (v6)"]
        if len(a) >= 3 and a[0] == "delete" and a[1] == "allow":
            m = re.fullmatch(r"(\d+)(/tcp)?", a[2])
            if m: self.rules.pop(int(m.group(1)), None); return ["Rule deleted", "Rule deleted (v6)"]
        return ["ERROR: Bad arguments"]

    # ───── red del laboratorio ─────
    def c_ping(self, a, s):
        n = 4; tg = None; i = 0
        while i < len(a):
            if a[i] == "-c" and i + 1 < len(a): n = int(a[i + 1]) if a[i + 1].isdigit() else 4; i += 2; continue
            if not a[i].startswith("-"): tg = a[i]
            i += 1
        if not tg: return ["ping: usage error: Destination address required"]
        ip = lab_ip(tg)
        if ip is None:
            if re.fullmatch(r"[\d.]+", tg) and not tg.startswith("10.13.37."): return ["ping: connect: Network is unreachable", BLOCK]
            if re.fullmatch(r"10\.13\.37\.\d+", tg):
                return [f"PING {tg} ({tg}) 56(84) bytes of data."] + [f"From 10.13.37.20 icmp_seq={k} Destination Host Unreachable" for k in range(1, n + 1)] + \
                       ["", f"--- {tg} ping statistics ---", f"{n} packets transmitted, 0 received, +{n} errors, 100% packet loss, time {n * 1000 - 1}ms"]
            return [f"ping: {tg}: Name or service not known"]
        h = LAB_HOSTS[ip]; self.delay = 0.45; ts = []
        out = [f"PING {tg} ({ip}) 56(84) bytes of data."]
        for k in range(1, n + 1):
            t = round(h["rtt"] + random.uniform(-0.05, 0.1), 3); ts.append(t)
            out.append(f"64 bytes from {ip}: icmp_seq={k} ttl={h['ttl']} time={t} ms")
        out += ["", f"--- {tg} ping statistics ---", f"{n} packets transmitted, {n} received, 0% packet loss, time {(n - 1) * 1000 + 51}ms",
                f"rtt min/avg/max/mdev = {min(ts):.3f}/{sum(ts) / n:.3f}/{max(ts):.3f}/{(max(ts) - min(ts)) / 2:.3f} ms"]
        return out

    def c_nmap(self, a, s):
        flags = []; tg = []; i = 0
        while i < len(a):
            if a[i] in ("-p", "-oN", "-oX"): i += 2; continue
            (flags if a[i].startswith("-") else tg).append(a[i]); i += 1
        if not tg: return ["Nmap 7.94 ( https://nmap.org )", "Usage: nmap [Scan Type(s)] [Options] {target specification}"]
        t = tg[0]; head = "Starting Nmap 7.94 ( https://nmap.org ) at {date}"
        if t == "10.13.37.0/24":
            if "-sn" not in flags: return ["[LAB] Para redes completas usa descubrimiento de hosts: nmap -sn 10.13.37.0/24"]
            out = [head]
            for ip, h in LAB_HOSTS.items():
                out += [f"Nmap scan report for {h['name']} ({ip})" if ip != "10.13.37.10" else f"Nmap scan report for {ip}", f"Host is up ({h['rtt'] / 1000:.5f}s latency)."]
            return out + ["Nmap done: 256 IP addresses (3 hosts up) scanned in 2.41 seconds"]
        ip = lab_ip(t)
        if ip is None:
            if re.fullmatch(r"10\.13\.37\.\d+", t):
                return [head, "Note: Host seems down. If it is really up, but blocking our ping probes, try -Pn", "Nmap done: 1 IP address (0 hosts up) scanned in 3.05 seconds"]
            return [BLOCK]
        h = LAB_HOSTS[ip]; sv = "-sV" in flags
        out = [head, f"Nmap scan report for {h['name']} ({ip})", f"Host is up ({h['rtt'] / 1000:.5f}s latency).",
               f"Not shown: {1000 - len(h['ports'])} closed tcp ports (conn-refused)", "PORT     STATE SERVICE" + (" VERSION" if sv else "")]
        for p, svc, ver in h["ports"]:
            out.append(f"{str(p) + '/tcp':<9}open  {svc:<8}{ver}" if sv else f"{str(p) + '/tcp':<9}open  {svc}")
        if sv: out += ["", "Service detection performed. Please report any incorrect results at https://nmap.org/submit/ ."]
        else: out.append("")
        return out + [f"Nmap done: 1 IP address (1 host up) scanned in {6.52 if sv else 0.18} seconds"]

    def c_dig(self, a, s):
        short = "+short" in a; names = [x for x in a if not x.startswith(("+", "@"))]
        rtype = next((x.upper() for x in names if x.upper() in ("A", "TXT", "MX", "NS")), "A"); names = [x for x in names if x.upper() not in ("A", "TXT", "MX", "NS")]
        if not names: return ["; <<>> DiG 9.18.19-1-Debian <<>>", ";; global options: +cmd"]
        n = names[0].rstrip("."); ip = lab_ip(n)
        ans = []
        if n == "lab.academy.local" and rtype == "A": ans = ["10.13.37.15"]
        elif n == "lab.academy.local" and rtype == "TXT": ans = ['"v=spf1 ip4:10.13.37.0/24 -all"']
        elif ip and rtype == "A": ans = [ip]
        if short: return ans
        st = "NOERROR" if ans else "NXDOMAIN"
        out = ["", f"; <<>> DiG 9.18.19-1-Debian <<>> {' '.join(a)}", ";; global options: +cmd", ";; Got answer:",
               f";; ->>HEADER<<- opcode: QUERY, status: {st}, id: {random.randint(10000, 60000)}",
               f";; flags: qr rd ra; QUERY: 1, ANSWER: {len(ans)}, AUTHORITY: 0, ADDITIONAL: 1", "", ";; OPT PSEUDOSECTION:", "; EDNS: version: 0, flags:; udp: 1232",
               ";; QUESTION SECTION:", f";{n}.\t\tIN\t{rtype}", ""]
        if ans: out += [";; ANSWER SECTION:"] + [f"{n}.\t300\tIN\t{rtype}\t{x}" for x in ans] + [""]
        return out + [";; Query time: 2 msec", ";; SERVER: 10.13.37.1#53(10.13.37.1) (UDP)", ";; WHEN: {date}", ";; MSG SIZE  rcvd: 62", ""]

    def c_curl(self, a, s):
        head = any(x in ("-I", "--head") or (x.startswith("-") and not x.startswith("--") and "I" in x) for x in a)
        url = next((x for x in a if not x.startswith("-")), None)
        if not url: return ["curl: try 'curl --help' for more information"]
        m = re.fullmatch(r"(?:https?://)?([^/:]+)(?::\d+)?(/.*)?", url); host, path = (m.group(1), m.group(2) or "/") if m else (url, "/")
        ip = lab_ip(host)
        if ip is None:
            return [BLOCK] if re.search(r"\.|\d", host) and host != "localhost" else [f"curl: (6) Could not resolve host: {host}"]
        if ip == "10.13.37.10": return [f"curl: (7) Failed to connect to {host} port 80 after 1 ms: Couldn't connect to server"]
        gw = ip == "10.13.37.1"; ok = path in ("/", "/index.html", "/login")
        hd = [f"HTTP/1.1 {'200 OK' if ok else '404 Not Found'}", "Date: Tue, 17 Nov 2026 08:51:12 GMT",
              "Server: " + ("lighttpd/1.4.71" if gw else "Apache/2.4.58 (Debian)")]
        if ok and path == "/login": hd.append("Set-Cookie: session=9f2c1a7e44b0; Path=/")
        if ok: hd += ["Last-Modified: Mon, 02 Nov 2026 09:14:03 GMT", 'ETag: "2a3b-60f1c4e8b2c40"', "Accept-Ranges: bytes", "Content-Length: 10875", "Vary: Accept-Encoding"]
        hd += ["Content-Type: text/html; charset=UTF-8", ""]
        if head: return hd
        return ["<html><body><h1>Tienda Demo</h1></body></html>"] if ok else ["<h1>404 Not Found</h1>"]

    # ───── herramientas reales de Parrot/Kali (salida simulada; vm.py nunca ejecuta nada real) ─────
    def _tgt(self, a):
        """Extrae el primer token que parezca un host/IP/URL del lab (o None)."""
        for x in a:
            m = re.search(r"(?:\w+://)?([\w\.\-]+\.(?:local|lab)|10\.13\.37\.\d+)", x)
            if m: return m.group(1)
        return None

    def c_hydra(self, a, s):
        if not a: return ["Hydra v9.5 (c) 2023 by van Hauser/THC - for legal purposes only", "Usage: hydra -l <user> -P <wordlist> <service>://<ip>"]
        tg = self._tgt(a)
        if tg is None: return [BLOCK]
        svc = next((x.split("://")[0] for x in a if "://" in x), "ssh")
        return ["Hydra v9.5 (c) 2023 by van Hauser/THC - for legal purposes only (usar SOLO con autorización)",
                "[DATA] max 16 tasks per 1 server, overall 16 tasks, 14344399 login tries (l:1/p:14344399), ~896525 tries per task",
                f"[DATA] attacking {svc}://{tg}:22/" if svc == "ssh" else f"[DATA] attacking {svc}://{tg}/",
                "[STATUS] 1024.00 tries/min, 1024 tries in 00:01h", "1 of 1 target successfully completed, 1 valid password found",
                "Hydra (https://github.com/vanhauser-thc/thc-hydra) finished."]

    def c_john(self, a, s):
        if not a: return ["Usage: john [--wordlist=FILE] [hash-file]"]
        return ["Using default input encoding: UTF-8", "Loaded 1 password hash (Raw-MD5 [MD5 128/128 SSE2 4x3])",
                "Press 'q' or Ctrl-C to abort, almost any other key for status",
                "1g 0:00:00:02 DONE (2026-11-19 10:30) 0.5000g/s 1024p/s 1024c/s 1024C/s",
                "Use the \"--show\" option to display all of the cracked passwords reliably", "Session completed."]

    def c_hashcat(self, a, s):
        if not a: return ["Usage: hashcat -m <modo> <archivo_hashes> <diccionario>"]
        return ["hashcat (v6.2.6) starting", "", "Dictionary cache built:", "* Filename..: diccionario.txt", "", "Session..........: hashcat",
                "Status...........: Cracked", "Recovered........: 1/1 (100.00%) Digests", "Started: Thu Nov 19 10:30:00 2026", "Stopped: Thu Nov 19 10:30:04 2026"]

    def c_sqlmap(self, a, s):
        tg = self._tgt(a)
        if not a: return ["Usage: sqlmap -u <URL> --data='<post>' --batch"]
        if tg is None: return [BLOCK]
        return ["        ___", "       __H__", " ___ ___[\"]_____ ___ ___  {1.8}", "|_ -| . [']     | .'| . |", "|___|_  [,]_|_|_|__,|  _|",
                "      |_|V...       |_|   https://sqlmap.org", "", "[*] starting @ 10:31:02 /2026-11-19/", "",
                "[10:31:04] [WARNING] heuristic (basic) test shows that parameter might be injectable",
                "[10:31:07] [INFO] testing 'AND boolean-based blind - WHERE or HAVING clause'",
                "[10:31:09] [INFO] the back-end DBMS is MySQL", "back-end DBMS: MySQL >= 8.0",
                f"[10:31:12] [INFO] fetched data logged to text files under '/root/.local/share/sqlmap/output/{tg}'"]

    def c_nikto(self, a, s):
        tg = self._tgt(a)
        if not a: return ["Usage: nikto -h <URL>"]
        if tg is None: return [BLOCK]
        return ["- Nikto v2.5.0", "---------------------------------------------------------------------------",
                f"+ Target Hostname:    {tg}", "+ Target Port:        80", "+ Server: Apache/2.4.58 (Debian)",
                "+ /: The X-Content-Type-Options header is not set.", "+ /: The anti-clickjacking X-Frame-Options header is not present.",
                "+ /admin/: This might be interesting.", "+ /backup.zip: This might be interesting: a backup file was found.",
                "+ 7863 requests: 0 error(s) and 4 item(s) reported on remote host", "+ End Time: 2026-11-19 10:32:46 (GMT-6) (36 seconds)"]

    def c_gobuster(self, a, s):
        tg = self._tgt(a)
        if not a or a[0] != "dir": return ["Usage: gobuster dir -u <URL> -w <wordlist>"]
        if tg is None: return [BLOCK]
        return ["===============================================================", "Gobuster v3.6", "===============================================================",
                f"[+] Url:          http://{tg}/", "[+] Method:       GET", "[+] Threads:      10", "===============================================================",
                "/admin                (Status: 301)", "/backup.zip           (Status: 200)", "/login.php            (Status: 200)", "/uploads              (Status: 301)",
                "===============================================================", "Finished", "==============================================================="]

    def c_searchsploit(self, a, s):
        if not a: return ["Usage: searchsploit <producto> <versión>"]
        q = " ".join(a).lower()
        db = [("Apache 2.4.49 - Path Traversal & Remote Code Execution", "multiple/webapps/50383.py", "apache 2.4.49"),
              ("OpenSSH < 7.4 - ssh-agent Protocol Mismatch (PKCS#11, CVE-2016-10009)", "linux/local/39569.py", "openssh"),
              ("vsftpd 2.3.4 - Backdoor Command Execution", "unix/remote/49757.py", "vsftpd")]
        rows = [(t, p) for t, p, kw in db if kw in q]
        out = ["---------------------------------------------- ---------------------------------",
               " Exploit Title                                 |  Path", "---------------------------------------------- ---------------------------------"]
        out += [f" {t:<46} | {p}" for t, p in rows] if rows else [" (sin resultados en esta base de datos del laboratorio)"]
        return out + ["---------------------------------------------- ---------------------------------"]

    def c_smbclient(self, a, s):
        share = next((x for x in a if x.startswith("//")), None)
        if not share: return ["Usage: smbclient //<IP>/<recurso> -N"]
        if lab_ip(share[2:].split("/")[0]) is None and not re.fullmatch(r"10\.13\.37\.\d+", share[2:].split("/")[0]): return [BLOCK]
        if "-N" not in a: return ["Enter WORKGROUP\\root's password:"]
        return ["Anonymous login successful", 'Try "help" to get a list of possible commands.',
                "  respaldo_db.sql                     N    48213  Mon Nov 10 2026", "  credenciales_viejas.txt             N      512  Mon Nov 10 2026"]

    def c_enum4linux(self, a, s):
        tg = self._tgt(a)
        if not a: return ["Usage: enum4linux <IP>"]
        if tg is None: return [BLOCK]
        return ["Starting enum4linux v0.9.5", f"Target ........... {tg}", "", "Share Enumeration:",
                f"//{tg}/backups  Mapping: OK Listing: OK  (sin contraseña)", f"//{tg}/IPC$     Mapping: OK Listing: DENIED",
                "", "Users:", "user:[deploy] rid:[0x3e9]", "user:[ana] rid:[0x3ea]"]

    def c_nc(self, a, s):
        flags = [x for x in a if x.startswith("-")]; args = [x for x in a if not x.startswith("-")]
        if any("l" in f for f in flags):
            port = args[0] if args else "4444"
            return [f"listening on [any] {port} ...", "connect to [10.13.37.10] from web01 [10.13.37.15] 51422"]
        if len(args) >= 2:
            host, port = args[0], args[1]
            if lab_ip(host) is None and not re.fullmatch(r"10\.13\.37\.\d+", host): return [BLOCK]
            if port == "22": return ["SSH-2.0-OpenSSH_5.3"]
            return [f"nc: connect to {host} port {port} (tcp) failed: Connection refused"]
        return ["usage: nc [-l] [-v] [-n] hostname port"]


# ───────────── archivos de los módulos de hacking especializado (niveles 51-70) ─────────────
def _extra_files():
    f = {}
    f["camaras_scan.txt"] = "\n".join([
        "# Inventario de cámaras IP (laboratorio · autorizado)",
        "cam01 10.13.37.41 554/rtsp auth=none   fw=1.0.2 creds=default",
        "cam02 10.13.37.42 554/rtsp auth=basic  fw=2.4.1 creds=changed",
        "cam03 10.13.37.43 554/rtsp auth=none   fw=1.0.2 creds=changed",
        "cam04 10.13.37.44 80/http  auth=basic  fw=2.4.1 creds=default",
        "cam05 10.13.37.45 554/rtsp auth=digest fw=3.1.0 creds=changed",
        "cam06 10.13.37.46 554/rtsp auth=none   fw=2.4.1 creds=default",
        "cam07 10.13.37.47 80/http  auth=none   fw=1.0.2 creds=changed",
        "cam08 10.13.37.48 554/rtsp auth=digest fw=3.1.0 creds=changed"]) + "\n"
    f["iot_inventario.csv"] = "\n".join([
        "dispositivo,tipo,usuario,pass_cambiada,firmware",
        "cam-lobby,camara,admin,no,2021", "cam-parking,camara,admin,si,2023", "router-oficina,router,admin,no,2019",
        "impresora-3p,impresora,admin,no,2020", "termostato-1,sensor,admin,si,2024", "nvr-01,grabador,admin,no,2022",
        "puerta-ctrl,control,admin,si,2023"]) + "\n"
    f["red_plano.txt"] = "\n".join([
        "# Plano lógico de red (VLAN)",
        "vlan10  oficinas     10.20.10.0/24  pc-ana pc-luis cam01",
        "vlan20  servidores   10.20.20.0/24  web01 db01",
        "vlan30  invitados    10.20.30.0/24  wifi-visitas",
        "vlan40  iot-aislada  10.20.40.0/24  cam02 cam03 termostato-1",
        "regla: vlan40 -> vlan20 DENEGADO", "regla: vlan40 -> internet SOLO NTP y actualizaciones"]) + "\n"
    f["rtsp_urls.txt"] = "\n".join([
        "rtsp://cam01.lab:554/stream1   tls=no   auth=none", "rtsps://cam02.lab:322/stream1  tls=yes  auth=digest",
        "rtsp://cam03.lab:554/stream1   tls=no   auth=basic", "rtsps://cam05.lab:322/stream1  tls=yes  auth=digest",
        "rtsp://cam06.lab:554/stream1   tls=no   auth=none"]) + "\n"
    f["historia_telefonia.txt"] = "\n".join([
        "1960s  Las troncales usan tonos de control EN LA MISMA línea de voz (señalización en banda)",
        "1960s  Un tono de 2600 Hz le indica a la central que la línea está libre",
        "1971   Los «phreakers» descubren que reproducir ese tono controla la red",
        "1976   Las compañías migran a señalización FUERA de banda (canal separado)",
        "1980s  SS7: la señalización viaja por una red aparte de la voz",
        "2000s  VoIP/SIP vuelve a mezclar señalización y medios, ahora sobre Internet"]) + "\n"
    sip = []
    t = 0
    for i in range(20):
        t += 7; sip.append(f"Nov 17 02:{14 + t // 60:02d}:{t % 60:02d} pbx01 sip: REGISTER 401 from 203.0.113.9 ext={100 + i}")
        if i % 7 == 3: sip.append(f"Nov 17 02:{14 + t // 60:02d}:{(t + 2) % 60:02d} pbx01 sip: REGISTER 200 from 10.13.37.30 ext=101")
        if i % 7 == 5: sip.append(f"Nov 17 02:{14 + t // 60:02d}:{(t + 3) % 60:02d} pbx01 sip: REGISTER 401 from 198.51.100.4 ext=100")
    f["sip.log"] = "\n".join(sip) + "\n"
    cdr = ["fecha,hora,ext,destino,segundos"]
    for i, (h, e, d, s) in enumerate([("09:12", 101, "+525512345678", 120), ("09:40", 102, "+523312345678", 64), ("10:05", 103, "+525587654321", 300),
                                       ("11:30", 101, "+525511112222", 45), ("13:15", 102, "+523399990000", 210), ("15:02", 103, "+525500001111", 90),
                                       ("16:48", 101, "+525533334444", 150), ("17:20", 102, "+523355556666", 75)]):
        cdr.append(f"2026-11-16,{h},{e},{d},{s}")
    for i in range(6): cdr.append(f"2026-11-17,03:{5 + i * 7:02d},104,+99912345{i},{600 + i * 40}")
    f["cdr.csv"] = "\n".join(cdr) + "\n"
    f["llamada_sospechosa.txt"] = "\n".join([
        '[03:12] Llamada entrante · Caller ID: "BANCO SEGURO" (+52 55 0000 0000)',
        "Voz: Buenas tardes, le habla seguridad del banco. Detectamos un cargo sospechoso en su cuenta.",
        "Voz: Para cancelarlo necesito que me lea el código de 6 dígitos que le acaba de llegar por SMS.",
        "Voz: Es urgente: si cuelga, su cuenta se bloqueará en 10 minutos."]) + "\n"
    f["bandas.txt"] = "\n".join([
        "BANDA        FRECUENCIA          USOS COMUNES                  LICENCIA",
        "Aviación     118-137 MHz         voz de torres y aviones       transmitir: solo con licencia",
        "ADS-B        1090 MHz            posición de aviones           recibir: libre",
        "ISM 433      433.05-434.79 MHz   mandos, sensores, estaciones  libre (potencia limitada)",
        "ISM 868/915  868 / 915 MHz       IoT, LoRa                     libre (potencia limitada)",
        "Wi-Fi/BT     2.4 GHz             redes y accesorios            libre (potencia limitada)",
        "Celular      700-2600 MHz        telefonía móvil               operadores con licencia"]) + "\n"
    f["adsb.txt"] = "\n".join([
        "hora      icao    vuelo    alt(ft)  vel(kt)",
        "12:01:04  A1B2C3  VIV1234  34000    450", "12:01:09  D4E5F6  AMX567   36000    470", "12:01:15  0A1B2C  CMP890   31000    430",
        "12:01:21  A1B2C3  VIV1234  34100    452", "12:01:26  D4E5F6  AMX567   36000    471", "12:01:33  3C4D5E  AMX567   28000    410",
        "12:01:40  0A1B2C  CMP890   31200    432", "12:01:47  6F7A8B  VIV1234  22000    380", "12:01:52  D4E5F6  AMX567   36100    470",
        "12:01:58  0A1B2C  CMP890   31300    433"]) + "\n"
    f["captura_433.txt"] = "\n".join([
        "# Captura de LABORATORIO (solo recepción) · 3 pulsaciones por dispositivo",
        "Dispositivo A (mando de portón antiguo):", "  pulsación 1 -> 0xA5C3F1", "  pulsación 2 -> 0xA5C3F1", "  pulsación 3 -> 0xA5C3F1",
        "Dispositivo B (llavero moderno):", "  pulsación 1 -> 0x7F21C9", "  pulsación 2 -> 0xD04E85", "  pulsación 3 -> 0x3B9A60"]) + "\n"
    f["sensores_433.txt"] = "\n".join([
        "2026-11-17 08:01 model=Puerta-X id=17 estado=cerrada", "2026-11-17 08:12 model=Temp-T2 id=03 temp=21.4C",
        "2026-11-17 08:30 model=Puerta-X id=17 estado=abierta", "2026-11-17 08:31 model=Puerta-X id=17 estado=cerrada",
        "2026-11-17 09:00 model=Temp-T2 id=03 temp=21.9C", "2026-11-17 09:05 model=Puerta-X id=22 estado=abierta",
        "2026-11-17 09:06 model=Puerta-X id=22 estado=cerrada", "2026-11-17 10:00 model=Temp-T2 id=03 temp=22.3C",
        "2026-11-17 10:40 model=Puerta-X id=17 estado=abierta", "2026-11-17 11:00 model=Temp-T2 id=03 temp=22.8C"]) + "\n"
    f["wifi_scan.txt"] = "\n".join([
        "SSID           BSSID              CH  SEÑAL  CIFRADO",
        "OficinaLab     aa:bb:cc:00:00:01  36  -45    WPA3", "OficinaLab-2G  aa:bb:cc:00:00:02  6   -52    WPA2",
        "Invitados      aa:bb:cc:00:00:03  11  -60    WPA2", "CamaraVieja    aa:bb:cc:00:00:04  1   -71    WEP",
        "CafeLibre      aa:bb:cc:00:00:05  11  -66    ABIERTA", "Impresora-Dir  aa:bb:cc:00:00:06  6   -58    WPA2"]) + "\n"
    f["wifi_scan2.txt"] = "\n".join([
        "SSID       BSSID              CH  SEÑAL  CIFRADO",
        "CafeLab    aa:bb:cc:11:00:01  6   -70    WPA2", "CafeLab    de:ad:be:ef:00:99  6   -38    ABIERTA",
        "Invitados  aa:bb:cc:11:00:02  11  -61    WPA2"]) + "\n"
    f["bt_scan.txt"] = "\n".join([
        "DISPOSITIVO        MAC                MODO      EMPAREJADO",
        "Auriculares-Ana    11:22:33:44:55:01  oculto    si", "Altavoz-Sala       11:22:33:44:55:02  visible   no",
        "Teclado-Luis       11:22:33:44:55:03  visible   si", "Reloj-Marta        11:22:33:44:55:04  oculto    si",
        "Impresora-Mov      11:22:33:44:55:05  visible   no"]) + "\n"
    f["badges_inventario.csv"] = "\n".join([
        "empleado,tecnologia,frecuencia", "ana,EM4100,125kHz", "luis,MIFARE Classic,13.56MHz", "marta,EM4100,125kHz",
        "pedro,MIFARE DESFire EV3,13.56MHz", "sofia,EM4100,125kHz", "raul,MIFARE Classic,13.56MHz"]) + "\n"
    f["uart_boot.log"] = "\n".join([
        "[    0.000000] Booting Linux on physical CPU 0x0", "[    1.832114] mmc0: new high speed SDHC card",
        "[    3.411022] systemd[1]: Starting Camera Service...", "[    4.022310] cam_service: stream started on :554",
        "Welcome to CamOS 1.0.2 (ttyS0)", "cam01 login: root (automatic login)", "root@cam01:/# "]) + "\n"
    f["firmware_strings.txt"] = "\n".join([
        "/etc/passwd", "admin_password=admin123", "api_key=AKIA-LAB-EXAMPLE-0000", "ntp_server=pool.ntp.org", "debug_telnet=enabled",
        "update_url=http://fw.example.lab/update.bin", "tls_verify=false", "log_level=info"]) + "\n"
    acc = []
    for h, b, d in [("08:50", 1001, "A"), ("08:52", 1018, "A"), ("08:55", 1042, "A"), ("08:56", 1107, "B"), ("09:01", 1023, "A"), ("09:04", 1055, "B"),
                    ("09:10", 1018, "B"), ("09:22", 1001, "B"), ("12:30", 1042, "A"), ("12:41", 1023, "A"), ("13:20", 1055, "A"), ("17:58", 1018, "A")]:
        acc.append(f"{h} badge {b} puerta-{d} ok")
    for i in range(5): acc.append(f"02:{10 + i:02d} badge 1042 puerta-datacenter denegado")
    acc.append("18:40 badge 1107 puerta-B denegado")
    f["accesos.log"] = "\n".join(sorted(acc)) + "\n"
    f["can_dump.log"] = "\n".join([
        "can0  244  [8]  00 00 3F 80 00 00 00 00", "can0  1A0  [8]  01 02 00 00 00 00 00 00", "can0  3E9  [8]  00 00 00 00 00 00 00 11",
        "can0  244  [8]  00 00 40 00 00 00 00 00", "can0  1A0  [8]  01 02 00 00 00 00 00 00", "can0  7DF  [8]  02 01 0C 00 00 00 00 00",
        "can0  244  [8]  00 00 40 80 00 00 00 00", "can0  3E9  [8]  00 00 00 00 00 00 00 12"]) + "\n"
    return f

FILE_CONTENT.update(_extra_files())
