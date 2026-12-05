"""Constancias y diplomas de GROWTHHACKING 3.0 ACADEMY (PDF puro en Python, sin librerías) + perfil en HTML.

build_all(info, web_dir, copy_dirs) -> dict con rutas.  Todo se genera solo; si falta algo no rompe el juego.
"""
import os, json, math, zlib, hashlib, zipfile, shutil, datetime, unicodedata, pickle, struct

BG, PANEL, WHITE, MID, DIM, GOLD = "070B18", "101A36", "F4F7FF", "B9C4E4", "6F7BA0", "F5C542"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

_HV = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + [278, 278, 584, 584, 584, 556, 1015,
       667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611,
       278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278,
       556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
_HB = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + [333, 333, 584, 584, 584, 611, 975,
       722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611,
       333, 278, 333, 584, 556, 333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333,
       611, 556, 778, 556, 556, 500, 389, 280, 389, 584]
_W = {"F1": _HV, "F2": _HB, "F3": _HV}
FONTS = {"F1": "Helvetica", "F2": "Helvetica-Bold", "F3": "Helvetica-Oblique"}


def _rgb(hexc): return " ".join(f"{int(hexc[i:i + 2], 16) / 255:.3f}" for i in (0, 2, 4))
def _base(ch):
    if 32 <= ord(ch) <= 126: return ch
    d = unicodedata.normalize("NFD", ch)[0]
    return d if 32 <= ord(d) <= 126 else "?"
def width(s, font, size, sp=0.0): return sum(_W[font][ord(_base(c)) - 32] for c in s) * size / 1000 + sp * len(s)
def _esc(s): return s.encode("cp1252", "replace").decode("latin-1").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class Page:
    def __init__(self, w=842, h=595): self.w, self.h, self.o, self.imgs = w, h, [], []
    def image(self, img, x, y, w, h):
        n = f"Im{len(self.imgs) + 1}"; self.imgs.append((n, img)); self.o.append(f"q {w:.2f} 0 0 {h:.2f} {x:.2f} {y:.2f} cm /{n} Do Q")
    def rect(self, x, y, w, h, fill=None, stroke=None, lw=1):
        self._paint(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re", fill, stroke, lw)
    def poly(self, pts, fill=None, stroke=None, lw=1, close=True):
        p = f"{pts[0][0]:.2f} {pts[0][1]:.2f} m " + " ".join(f"{x:.2f} {y:.2f} l" for x, y in pts[1:]) + (" h" if close else "")
        self._paint(p, fill, stroke, lw)
    def line(self, x1, y1, x2, y2, color=GOLD, lw=1): self._paint(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l", None, color, lw)
    def circle(self, cx, cy, r, fill=None, stroke=None, lw=1):
        k = 0.5523 * r
        self._paint(f"{cx + r:.2f} {cy:.2f} m {cx + r:.2f} {cy + k:.2f} {cx + k:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c {cx - k:.2f} {cy + r:.2f} {cx - r:.2f} {cy + k:.2f} {cx - r:.2f} {cy:.2f} c "
                    f"{cx - r:.2f} {cy - k:.2f} {cx - k:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c {cx + k:.2f} {cy - r:.2f} {cx + r:.2f} {cy - k:.2f} {cx + r:.2f} {cy:.2f} c h", fill, stroke, lw)
    def _paint(self, path, fill, stroke, lw):
        op = "B" if fill and stroke else "f" if fill else "S"
        pre = (f"{_rgb(fill)} rg " if fill else "") + (f"{_rgb(stroke)} RG {lw} w 1 J 1 j " if stroke else "")
        self.o.append(f"{pre}{path} {op}")
    def text(self, x, y, s, font="F1", size=12, color=WHITE, sp=0.0, align="c"):
        w = width(s, font, size, sp)
        x0 = x - w / 2 if align == "c" else x - w if align == "r" else x
        self.o.append(f"BT /{font} {size} Tf {_rgb(color)} rg {sp} Tc {x0:.2f} {y:.2f} Td ({_esc(s)}) Tj ET")
        return w
    def bytes(self): return "\n".join(self.o).encode("latin-1")


def save_pdf(page, path, title="Constancia"):
    objs = []
    def add(b): objs.append(b); return len(objs)
    cat = add(b""); pages = add(b""); pg = add(b"")
    fonts = {k: add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{n} /Encoding /WinAnsiEncoding >>".encode()) for k, n in FONTS.items()}
    xo = {}
    for name, im in page.imgs:
        sm = ""
        if im.get("alpha"):
            sid = add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n" % (im["w"], im["h"], len(im["alpha"])) + im["alpha"] + b"\nendstream")
            sm = f" /SMask {sid} 0 R"
        flt = "DCTDecode" if im["jpeg"] else "FlateDecode"
        xo[name] = add(f"<< /Type /XObject /Subtype /Image /Width {im['w']} /Height {im['h']} /ColorSpace /{im['cs']} /BitsPerComponent 8 /Filter /{flt}{sm} /Length {len(im['data'])} >>\nstream\n".encode() + im["data"] + b"\nendstream")
    comp = zlib.compress(page.bytes(), 9); cont = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(comp) + comp + b"\nendstream")
    info = add(f"<< /Title ({_esc(title)}) /Author (GrowthHacking 3.0 Academy) /Creator (GrowthHacking 3.0 Academy) >>".encode("latin-1"))
    objs[cat - 1] = f"<< /Type /Catalog /Pages {pages} 0 R >>".encode()
    objs[pages - 1] = f"<< /Type /Pages /Kids [{pg} 0 R] /Count 1 >>".encode()
    res = " ".join(f"/{k} {v} 0 R" for k, v in fonts.items()); xr = (" /XObject << " + " ".join(f"/{k} {v} 0 R" for k, v in xo.items()) + " >>") if xo else ""
    objs[pg - 1] = f"<< /Type /Page /Parent {pages} 0 R /MediaBox [0 0 {page.w} {page.h}] /Resources << /Font << {res} >>{xr} >> /Contents {cont} 0 R >>".encode()
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"); offs = []
    for i, b in enumerate(objs, 1): offs.append(len(out)); out += f"{i} 0 obj\n".encode() + b + b"\nendobj\n"
    x = len(out); out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root {cat} 0 R /Info {info} 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    tmp = path + ".tmp"; open(tmp, "wb").write(out); os.replace(tmp, path)


# ───────────────────────── logo del usuario (PNG / JPG, sin librerías) ─────────────────────────
LOGO_NAMES = ["logo_academia.png", "logo_academia.jpg", "logo_academia.jpeg", "logo.png", "logo.jpg", "logo.jpeg", "logo_constancia.png", "logo_constancia.jpg", "logo_constancia.jpeg"]

def find_logo(dirs):
    for d in dirs:
        for n in LOGO_NAMES:
            p = os.path.join(d, n)
            if os.path.isfile(p): return p
    return None

def _jpeg(raw):
    i = 2
    while i < len(raw) - 9:
        if raw[i] != 0xFF: i += 1; continue
        m = raw[i + 1]
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7: i += 2; continue
        ln = struct.unpack(">H", raw[i + 2:i + 4])[0]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", raw[i + 5:i + 9]); comps = raw[i + 9]
            if comps == 4: raise ValueError("JPG en CMYK no soportado (guárdalo como PNG o JPG normal)")
            return {"w": w, "h": h, "cs": "DeviceGray" if comps == 1 else "DeviceRGB", "data": raw, "jpeg": True, "alpha": None}
        i += 2 + ln
    raise ValueError("JPG no válido")

def _png(raw):
    if raw[:8] != b"\x89PNG\r\n\x1a\n": raise ValueError("PNG no válido")
    pos, idat, pal, trns = 8, b"", None, None
    while pos < len(raw):
        ln, typ = struct.unpack(">I4s", raw[pos:pos + 8]); body = raw[pos + 8:pos + 8 + ln]; pos += 12 + ln
        if typ == b"IHDR": w, h, bd, ct, _, _, il = struct.unpack(">IIBBBBB", body)
        elif typ == b"PLTE": pal = body
        elif typ == b"tRNS": trns = body
        elif typ == b"IDAT": idat += body
        elif typ == b"IEND": break
    if bd != 8 or il != 0 or ct not in (0, 2, 3, 4, 6): raise ValueError("PNG no soportado: usa PNG normal de 8 bits (sin entrelazado)")
    if w * h > 2_000_000: raise ValueError("Logo demasiado grande: usa uno de máximo ~1400 px")
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]; stride = w * ch; data = zlib.decompress(idat); out = bytearray(); prev = bytearray(stride); p = 0
    for _ in range(h):
        f = data[p]; row = bytearray(data[p + 1:p + 1 + stride]); p += 1 + stride
        if f == 1:
            for k in range(ch, stride): row[k] = (row[k] + row[k - ch]) & 255
        elif f == 2: row = bytearray((a + b) & 255 for a, b in zip(row, prev))
        elif f == 3:
            for k in range(stride): row[k] = (row[k] + (((row[k - ch] if k >= ch else 0) + prev[k]) >> 1)) & 255
        elif f == 4:
            for k in range(stride):
                a = row[k - ch] if k >= ch else 0; b = prev[k]; c = prev[k - ch] if k >= ch else 0; pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                row[k] = (row[k] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out += row; prev = row
    n = w * h; alpha = None
    if ct == 0: rgb, cs = bytes(out), "DeviceGray"
    elif ct == 2: rgb, cs = bytes(out), "DeviceRGB"
    elif ct == 6:
        o = bytearray(3 * n); o[0::3], o[1::3], o[2::3] = out[0::4], out[1::4], out[2::4]; rgb, alpha, cs = bytes(o), bytes(out[3::4]), "DeviceRGB"
    elif ct == 4: rgb, alpha, cs = bytes(out[0::2]), bytes(out[1::2]), "DeviceGray"
    else:
        if not pal: raise ValueError("PNG con paleta dañada")
        o = bytearray(3 * n)
        for k, idx in enumerate(out): o[3 * k:3 * k + 3] = pal[3 * idx:3 * idx + 3]
        rgb, cs = bytes(o), "DeviceRGB"
        if trns: alpha = bytes(trns[idx] if idx < len(trns) else 255 for idx in out)
    return {"w": w, "h": h, "cs": cs, "data": zlib.compress(rgb, 6), "jpeg": False, "alpha": zlib.compress(alpha, 6) if alpha else None}

def load_logo(path, cache_dir):
    """Devuelve (imagen|None, mensaje). Cachea el PNG decodificado para no repetir el trabajo."""
    if not path: return None, "sin logo"
    st = os.stat(path); cp = os.path.join(cache_dir, ".logo_cache.pkl")
    try:
        c = pickle.load(open(cp, "rb"))
        if c["k"] == (path, st.st_mtime, st.st_size): return c["img"], "ok"
    except Exception: pass
    try:
        raw = open(path, "rb").read(); img = _jpeg(raw) if raw[:2] == b"\xff\xd8" else _png(raw)
    except Exception as e: return None, f"logo no usado: {e}"
    try: pickle.dump({"k": (path, st.st_mtime, st.st_size), "img": img}, open(cp, "wb"))
    except Exception: pass
    return img, "ok"


# ───────────────────────── diseño moderno ─────────────────────────
PALETA = ["22D3EE", "A78BFA", "34D399", "F59E0B", "F472B6", "60A5FA", "FB7185", "84CC16", "2DD4BF", "E879F9"]
def mix(a, b, t): return "".join(f"{int(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02X}" for i in (0, 2, 4))
def x256(n, fallback="22D3EE"):
    try:
        n = int(n)
        if 16 <= n <= 231: n -= 16; lv = [0, 95, 135, 175, 215, 255]; c = "%02X%02X%02X" % (lv[n // 36], lv[(n // 6) % 6], lv[n % 6])
        elif n >= 232: g = 8 + (n - 232) * 10; c = "%02X%02X%02X" % (g, g, g)
        else: return fallback
    except Exception: return fallback
    lum = (int(c[0:2], 16) * .3 + int(c[2:4], 16) * .59 + int(c[4:6], 16) * .11)
    return mix(c, "FFFFFF", 0.45) if lum < 90 else c

def hexagon(cx, cy, r, rot=90): return [(cx + r * math.cos(math.radians(rot + 60 * i)), cy + r * math.sin(math.radians(rot + 60 * i))) for i in range(6)]

def icon(p, cx, cy, r, acc):
    """Icono por defecto de la academia (si no pones tu logo)."""
    p.poly(hexagon(cx, cy, r), PANEL, acc, 2.2); p.poly(hexagon(cx, cy, r * 0.8), None, mix(acc, BG, 0.55), 0.8)
    p.poly([(cx - 0.42 * r, cy + 0.28 * r), (cx - 0.08 * r, cy), (cx - 0.42 * r, cy - 0.28 * r)], None, acc, r * 0.085, close=False)
    p.line(cx + 0.02 * r, cy - 0.30 * r, cx + 0.44 * r, cy - 0.30 * r, GOLD, r * 0.085)

def _wrap(s, font, size, maxw):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if width(t, font, size) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + ([cur] if cur else [])

def _fit(s, font, size, maxw):
    while width(s, font, size) > maxw and size > 9: size -= 1
    return size

def _cut(s, font, size, maxw):
    if width(s, font, size) <= maxw: return s
    while s and width(s + "…", font, size) > maxw: s = s[:-1]
    return s.rstrip() + "…"

def fecha_larga(iso):
    try: y, m, d = (int(x) for x in iso.split("-")); return f"{d} de {MESES[m - 1]} de {y}"
    except Exception: return iso

def draw(kind, d, logo=None):
    p = Page(); W, H = p.w, p.h; X0 = 56
    acc = d["acc"]; acc2 = d["acc2"]
    p.rect(0, 0, W, H, BG)
    r3 = 24 * math.sqrt(3)
    for row in range(-1, 26):
        for col in range(-1, 20):
            hx = col * r3 + (r3 / 2 if row % 2 else 0); hy = row * 36
            p.poly(hexagon(hx, hy, 24, 30), None, "0C1530", 0.7)
    for r in (70, 120, 170, 230, 290): p.circle(720, 420, r, None, mix(BG, acc, 0.10 if r != 170 else 0.28), 1.1 if r != 170 else 1.6)
    p.circle(720, 420, 5, acc)
    p.rect(0, 0, 14, H, acc)
    for i in range(70): p.rect(i * W / 70, H - 6, W / 70 + 1, 6, mix(acc, acc2, i / 69))
    p.rect(14, 0, 3, H, mix(acc, BG, 0.6))
    # marca + logo
    p.rect(X0, 492, 62, 62, PANEL, acc, 1.2)
    if logo: 
        s = min(52 / logo["w"], 52 / logo["h"]); lw, lh = logo["w"] * s, logo["h"] * s; p.image(logo, X0 + 31 - lw / 2, 523 - lh / 2, lw, lh)
    else: icon(p, X0 + 31, 523, 24, acc)
    p.text(X0 + 78, 531, "GROWTHHACKING 3.0 ACADEMY", "F2", 12.5, WHITE, 3, "l"); p.text(X0 + 78, 515, "Laboratorio educativo de ciberseguridad ética", "F1", 8.5, DIM, 0, "l")
    lab = "CONSTANCIA POR TEMA" if kind == "modulo" else "DIPLOMA DE RUTA"; lw_ = width(lab, "F2", 8, 2.2) + 24
    p.rect(W - 56 - lw_, 523, lw_, 22, None, acc, 1); p.text(W - 56 - lw_ / 2, 530, lab, "F2", 8, acc, 2.2)
    # título
    p.text(X0, 452, "TEMA COMPLETADO" if kind == "modulo" else "RUTA COMPLETADA", "F2", 9, acc, 3.5, "l")
    p.text(X0, 400, "CONSTANCIA" if kind == "modulo" else "DIPLOMA", "F2", 54, WHITE, 1, "l")
    p.text(X0, 372, d["tema"], "F2", _fit(d["tema"], "F2", 20, 690), acc, 0.5, "l")
    p.text(X0, 340, "SE OTORGA A", "F2", 8.5, DIM, 3.5, "l")
    ns = _fit(d["player"], "F2", 40, 620); p.text(X0, 300, d["player"], "F2", ns, WHITE, 0, "l"); p.rect(X0, 286, 64, 3, acc)
    y = 264
    for ln in _wrap(d["body"], "F1", 11.5, 540)[:3]: p.text(X0, y, ln, "F1", 11.5, MID, 0, "l"); y -= 16
    # chips de temas
    x = X0; cy_ = 186
    for t in d["chips"]:
        t = _cut(t, "F1", 8, 190); w = width(t, "F1", 8, 0.3) + 18
        if x + w > 640: break
        p.rect(x, cy_, w, 20, mix(BG, acc, 0.12), mix(BG, acc, 0.6), 0.8); p.text(x + w / 2, cy_ + 6.5, t, "F1", 8, WHITE, 0.3); x += w + 8
    # estadísticas
    for i, (lab, val) in enumerate(d["stats"]):
        sx = X0 + i * 165
        if i: p.line(sx - 18, 108, sx - 18, 150, mix(BG, acc, 0.45), 1)
        p.text(sx, 128, val, "F2", _fit(val, "F2", 24, 140), WHITE, 0, "l"); p.text(sx, 110, lab, "F2", 7, DIM, 2.2, "l")
        p.rect(sx, 154, 22, 3, acc)
    # verificación (identicón)
    h = hashlib.sha256(d["codigo"].encode()).digest(); gx, gy, cs = 722, 108, 13
    for r_ in range(5):
        for c_ in range(5):
            cc = c_ if c_ < 3 else 4 - c_; on = (h[r_ * 3 + cc] >> 2) & 1
            p.rect(gx + c_ * cs, gy + r_ * cs, cs - 1.5, cs - 1.5, mix(acc, acc2, (r_ + c_) / 8) if on else PANEL)
    p.text(gx + 2.5 * cs, 96, "VERIFICACIÓN", "F2", 6.5, DIM, 1.6); p.text(gx + 2.5 * cs, 85, d["codigo"], "F2", 9, WHITE, 1)
    # firmas
    for sx, ttl, sub in ((X0, "GrowthHacking 3.0", "Dirección académica"), (X0 + 215, d["mentor"], f"Mentor · {d['char_short']}")):
        p.text(sx, 70, ttl, "F3", 15, WHITE, 0, "l"); p.line(sx, 63, sx + 175, 63, mix(BG, acc, 0.7), 1); p.text(sx, 51, sub.upper(), "F1", 7, DIM, 1.2, "l")
    p.text(X0, 30, f"Folio {d['folio']}   ·   Emitida el {fecha_larga(d['fecha'])}   ·   Documento educativo válido en nuestra comunidad GrowthHacking 3.0", "F1", 7, DIM, 0, "l")
    return p


def _codigo(d): return (lambda h: f"{h[:4]}-{h[4:8]}")(hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest().upper())
def _mmss(s):
    s = int(s or 0); return f"{s // 3600} h {s % 3600 // 60} min" if s >= 3600 else f"{s // 60}:{s % 60:02d} min"


# ───────────────────────── orquestador ─────────────────────────
def build_all(info, web_dir, copy_dirs=(), logo_dirs=()):
    """info: player, char, char_name, char_short, mentor, rank, points, total, levels=[{id,n,title,module,modname,pts,secs,done}], mod_meta={id:{color,desc}}.
    Genera: una constancia POR TEMA (módulo completo) y un DIPLOMA al completar la ruta. Perfil en perfil.html."""
    cdir = os.path.join(web_dir, "constancias"); os.makedirs(cdir, exist_ok=True)
    ip = os.path.join(cdir, "indice.json")
    try: idx = json.load(open(ip))
    except Exception: idx = {}
    hoy = datetime.date.today().isoformat(); lv = info["levels"]; mm = info.get("mod_meta", {})
    lp = find_logo(logo_dirs); logo, lmsg = load_logo(lp, web_dir); logo_web = ""
    if logo and lp:
        ext = os.path.splitext(lp)[1].lower(); logo_web = "logo" + ext
        try: shutil.copy(lp, os.path.join(web_dir, logo_web))
        except Exception: logo_web = ""
    lsig = f"{os.path.getmtime(lp):.0f}" if logo else "sin"
    base = dict(player=info["player"], char_name=info["char_name"], char_short=info["char_short"], mentor=info["mentor"])
    mods = {}
    for l in lv: mods.setdefault(l["module"], []).append(l)
    modules, keep = [], set()

    def emit(kind, key, fname, d, sig):
        meta = idx.get(key) or {}; fp = os.path.join(cdir, fname); keep.add(fname)
        if not os.path.exists(fp) or meta.get("sig") != sig + "|" + lsig:
            folio = "GH3-" + key.replace(":", "").upper() + "-" + hashlib.sha1((info["player"] + key).encode()).hexdigest()[:5].upper()
            d = dict(base, folio=folio, fecha=meta.get("fecha", hoy), **d); d["codigo"] = _codigo({k: v for k, v in d.items() if k != "fecha"})
            save_pdf(draw(kind, d, logo), fp, f"{'Constancia' if kind == 'modulo' else 'Diploma'} · {d['player']} · {d['tema']}")
            meta = {"fecha": d["fecha"], "sig": sig + "|" + lsig, "folio": folio, "codigo": d["codigo"]}
        idx[key] = meta; return meta

    for k, (mid, ls) in enumerate(mods.items()):
        mid_s = str(mid); color = x256(mm.get(mid, {}).get("color") or mm.get(mid_s, {}).get("color"), PALETA[k % len(PALETA)])
        desc = mm.get(mid, {}).get("desc") or mm.get(mid_s, {}).get("desc") or ""; nm = ls[0]["modname"]; dn = sum(1 for x in ls if x["done"]); pts = sum(x["pts"] for x in ls); secs = sum(x["secs"] for x in ls)
        m = dict(id=mid, name=nm, desc=desc, color="#" + color, k=dn, total=len(ls), pts=pts, done=dn == len(ls), file="", fecha="", folio="", tiempo=_mmss(secs))
        if m["done"]:
            acc2 = mix(color, PALETA[(k + 3) % len(PALETA)], 0.55)
            body = f"por completar los {len(ls)} niveles del tema «{nm}» en la ruta {info['char_name']}. {desc}".strip()
            meta = emit("modulo", f"m:{mid}", f"tema_{k + 1:02d}.pdf", dict(tema=nm, acc=color, acc2=acc2, body=body, chips=[x["title"] for x in ls][:6], mentor=info["mentor"],
                        stats=[("NIVELES", str(len(ls))), ("PUNTOS", str(pts)), ("TIEMPO", _mmss(secs))]), f"{pts}|{secs}|{info['player']}|{info['char']}|{nm}")
            m.update(file="constancias/" + f"tema_{k + 1:02d}.pdf", fecha=meta["fecha"], folio=meta["folio"])
        modules.append(m)
    n = sum(1 for l in lv if l["done"]); full = n >= info["total"] > 0
    dip = dict(done=full, n=n, total=info["total"], file="", fecha="", folio="")
    if full:
        meta = emit("diploma", "ruta", "diploma_ruta.pdf", dict(tema=f"Ruta {info['char_short']} · {info['char_name'].split('·')[-1].strip()}", acc=GOLD, acc2="22D3EE", mentor=info["mentor"],
                    body=f"por completar los {info['total']} niveles de la ruta {info['char_name']} en {len(mods)} temas, alcanzar el rango de {info['rank']} y demostrar método y ética en el laboratorio.",
                    chips=[x["name"] for x in modules][:8], stats=[("NIVELES", str(info["total"])), ("PUNTOS", str(info["points"])), ("RANGO", info["rank"])]), f"{n}|{info['points']}|{info['rank']}|{info['player']}|{info['char']}")
        dip.update(file="constancias/diploma_ruta.pdf", fecha=meta["fecha"], folio=meta["folio"])
    for f in os.listdir(cdir):
        if f.endswith(".pdf") and f not in keep:
            try: os.remove(os.path.join(cdir, f))
            except Exception: pass
    try: json.dump(idx, open(ip, "w"), indent=1)
    except Exception: pass
    zp = os.path.join(web_dir, "constancias_todas.zip")
    try:
        with zipfile.ZipFile(zp + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(keep): z.write(os.path.join(cdir, f), f)
        os.replace(zp + ".tmp", zp)
    except Exception: pass
    fn = os.path.join(web_dir, "perfil.html")
    open(fn, "w", encoding="utf-8").write(profile_html(info, modules, dip, logo_web))
    for cd in copy_dirs:
        try:
            dst = os.path.join(cd, "GrowthHacking3_Constancias"); os.makedirs(dst, exist_ok=True)
            for f in keep:
                s_, t_ = os.path.join(cdir, f), os.path.join(dst, f)
                if not os.path.exists(t_) or os.path.getmtime(s_) > os.path.getmtime(t_): shutil.copy(s_, t_)
            shutil.copy(fn, os.path.join(dst, "perfil.html"))
            if logo_web: shutil.copy(os.path.join(web_dir, logo_web), os.path.join(dst, logo_web))
        except Exception: pass
    return {"perfil": fn, "zip": zp, "pdfs": len(keep), "logo": lmsg, "logo_path": lp}


# ───────────────────────── perfil HTML ─────────────────────────
def _icon_svg(sz=64):
    pts = " ".join(f"{32 + 29 * math.cos(math.radians(90 + 60 * i)):.1f},{32 - 29 * math.sin(math.radians(90 + 60 * i)):.1f}" for i in range(6))
    return (f'<svg width="{sz}" height="{sz}" viewBox="0 0 64 64"><polygon points="{pts}" fill="#101a36" stroke="#22d3ee" stroke-width="3"/>'
            f'<polyline points="20,23 31,32 20,41" fill="none" stroke="#22d3ee" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<line x1="34" y1="42" x2="46" y2="42" stroke="#f5c542" stroke-width="4" stroke-linecap="round"/></svg>')

def profile_html(info, modules, dip, logo_web):
    data = dict(info={k: info[k] for k in ("player", "char_name", "char_short", "mentor", "rank", "points", "total")}, done=sum(1 for l in info["levels"] if l["done"]),
                modules=modules, dip=dip, logo=logo_web, hoy=fecha_larga(datetime.date.today().isoformat()))
    return TPL.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")).replace("__ICON__", _icon_svg(56))

TPL = r"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GrowthHacking 3.0 · Perfil y constancias</title><style>
:root{--bg:#070b18;--pn:#101a36;--ln:#1c2a55;--tx:#f4f7ff;--mid:#b9c4e4;--dim:#6f7ba0;--gold:#f5c542;--cy:#22d3ee}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif;
background-image:radial-gradient(800px 420px at 85% -5%,#14305f55,transparent),radial-gradient(600px 400px at 0 30%,#3b1d6b33,transparent)}
header{max-width:1100px;margin:auto;padding:20px 18px 6px;display:flex;gap:14px;align-items:center}header img,header svg{width:56px;height:56px;object-fit:contain;border:1px solid var(--ln);border-radius:12px;background:var(--pn);padding:5px}
header h1{margin:0;font-size:18px;letter-spacing:3px}header small{color:var(--dim)}main{max-width:1100px;margin:auto;padding:8px 18px 50px}
.hero{background:linear-gradient(135deg,#10214a,#0a1128);border:1px solid var(--ln);border-radius:18px;padding:20px;display:grid;grid-template-columns:1fr auto;gap:16px;align-items:center}
.hero h2{margin:0;font-size:30px}.hero .sub{color:var(--mid)}.stats{display:flex;gap:18px;flex-wrap:wrap;margin-top:14px}.stat b{display:block;font-size:22px}.stat span{font-size:10px;color:var(--dim);letter-spacing:2px}
.bar{height:6px;border-radius:6px;background:#0a1128;margin-top:16px;overflow:hidden}.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--cy),var(--gold))}
.ring{width:112px;height:112px}.btns{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0}.btn{background:var(--pn);border:1px solid var(--ln);color:var(--tx);padding:10px 15px;border-radius:12px;text-decoration:none;font-weight:600;cursor:pointer}
.btn.g{background:linear-gradient(135deg,#f5c542,#e39a1d);color:#1b1405;border:0}.btn:hover{filter:brightness(1.2)}
h3{margin:26px 0 12px;font-size:12px;letter-spacing:3px;color:var(--dim)}
.dip{position:relative;overflow:hidden;border-radius:18px;padding:22px;border:1px solid #f5c54255;background:linear-gradient(135deg,#1c1a10,#0d1226);display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.dip.off{border-color:var(--ln);background:var(--pn)}.dip h4{margin:0;font-size:20px}.dip p{margin:4px 0 0;color:var(--mid)}.dip .a{margin-left:auto;display:flex;gap:8px}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(260px,1fr))}
.card{position:relative;background:var(--pn);border:1px solid var(--ln);border-radius:16px;padding:16px 16px 14px;overflow:hidden}.card:before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--c)}
.card .k{font-size:10px;letter-spacing:2px;color:var(--c);font-weight:700}.card h4{margin:6px 0 4px;font-size:16px;line-height:1.25}.card p{margin:0;color:var(--dim);font-size:12.5px;min-height:34px}
.card .pb{height:5px;border-radius:5px;background:#0a1128;margin:12px 0 6px;overflow:hidden}.card .pb i{display:block;height:100%;background:var(--c)}.card .m{font-size:11.5px;color:var(--mid);display:flex;justify-content:space-between}
.card .a{display:flex;gap:6px;margin-top:12px}.card .a a{flex:1;text-align:center;font-size:12px;font-weight:700;padding:7px;border-radius:9px;text-decoration:none;background:var(--c);color:#06101f}.card .a a.s{background:transparent;color:var(--tx);border:1px solid var(--ln)}
.card.lock{opacity:.62}.card.lock .k{color:var(--dim)}.tag{display:inline-block;font-size:10px;padding:2px 8px;border-radius:20px;border:1px solid var(--ln);color:var(--dim);margin-left:6px}
@media(max-width:560px){.hero{grid-template-columns:1fr}.ring{display:none}.dip .a{margin-left:0}}@media print{body{background:#fff;color:#000}.btns{display:none}}
</style></head><body><header id="hd"></header><main id="app"></main>
<script>const D=__DATA__;const $=s=>document.querySelector(s);const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
$("#hd").innerHTML=(D.logo?`<img src="${esc(D.logo)}" alt="logo">`:`__ICON__`)+`<div><h1>GROWTHHACKING 3.0 ACADEMY</h1><small>Perfil del alumno y constancias</small></div>`;
const I=D.info,pct=Math.min(100,Math.round(100*D.done/Math.max(1,I.total))),nd=D.modules.filter(m=>m.done).length;
function mod(m){const p=Math.round(100*m.k/Math.max(1,m.total));return `<div class="card ${m.done?'':'lock'}" style="--c:${m.color}"><div class="k">${m.done?'CONSTANCIA DE TEMA':'TEMA EN CURSO'}</div><h4>${esc(m.name)}</h4><p>${esc(m.desc)}</p>
<div class="pb"><i style="width:${p}%"></i></div><div class="m"><span>${m.k}/${m.total} niveles</span><span>${m.done?esc(m.pts)+' pts · '+esc(m.tiempo):p+'%'}</span></div>
${m.done?`<div class="a"><a href="${m.file}" target="_blank">Ver PDF</a><a class="s" href="${m.file}" download>Descargar</a></div><div class="m" style="margin-top:8px;color:var(--dim)"><span>${esc(m.folio)}</span><span>${esc(m.fecha)}</span></div>`:''}</div>`}
const d=D.dip;
$("#app").innerHTML=`<section class="hero"><div><h2>${esc(I.player)}</h2><div class="sub">${esc(I.char_name)} · mentor ${esc(I.mentor)}</div>
<div class="stats"><div class="stat"><b>${esc(I.rank)}</b><span>RANGO</span></div><div class="stat"><b>${I.points}</b><span>PUNTOS</span></div><div class="stat"><b>${D.done}/${I.total}</b><span>NIVELES</span></div><div class="stat"><b>${nd}/${D.modules.length}</b><span>TEMAS</span></div></div><div class="bar"><i style="width:${pct}%"></i></div></div>
<svg class="ring" viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.9" fill="none" stroke="#1c2a55" stroke-width="2.6"/><circle cx="18" cy="18" r="15.9" fill="none" stroke="#f5c542" stroke-width="2.6" stroke-dasharray="${pct} ${100-pct}" stroke-dashoffset="25" stroke-linecap="round"/><text x="18" y="20.6" text-anchor="middle" fill="#f4f7ff" font-size="8" font-weight="700">${pct}%</text></svg></section>
<div class="btns">${nd||d.done?`<a class="btn g" href="constancias_todas.zip" download>⬇ Descargar todas (.zip)</a>`:''}<button class="btn" onclick="print()">🖨 Imprimir</button><a class="btn" href="mapa_misiones.html">🌍 Planeta y mapa</a></div>
<h3>DIPLOMA DE LA RUTA COMPLETA</h3><div class="dip ${d.done?'':'off'}"><div><h4>${d.done?'🎓 Diploma de '+esc(I.char_short)+' conseguido':'🔒 Diploma de '+esc(I.char_short)}</h4><p>${d.done?esc(d.folio)+' · '+esc(d.fecha):'Completa los '+d.total+' niveles de tu ruta ('+d.n+' hechos).'}</p></div>
${d.done?`<div class="a"><a class="btn g" href="${d.file}" target="_blank">Ver PDF</a><a class="btn" href="${d.file}" download>Descargar</a></div>`:''}</div>
<h3>CONSTANCIAS POR TEMA</h3><div class="grid">${[...D.modules].sort((a,b)=>b.done-a.done).map(mod).join("")}</div>
<p style="color:var(--dim);font-size:12px;margin-top:26px">Actualizado el ${esc(D.hoy)} · Documento educativo válido en nuestra comunidad GrowthHacking 3.0.</p>`;</script></body></html>"""
