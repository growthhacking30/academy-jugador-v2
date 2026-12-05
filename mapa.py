# -*- coding: utf-8 -*-
"""Mapa del mundo en ASCII con animación de enlace (barrido, pulso, ruta y objetivo). Solo librería estándar."""
import math, sys, time

_POLYS = [
    [(-168, 66), (-140, 70), (-100, 72), (-80, 70), (-60, 60), (-55, 50), (-67, 44), (-75, 35), (-81, 25), (-97, 26), (-97, 18), (-87, 21), (-83, 10), (-77, 8),
     (-90, 14), (-105, 20), (-117, 32), (-124, 40), (-125, 49), (-135, 58), (-150, 60), (-165, 60)],                                   # Norteamérica
    [(-55, 60), (-45, 60), (-20, 70), (-20, 82), (-60, 82), (-72, 76)],                                                                  # Groenlandia
    [(-80, 10), (-62, 11), (-50, 0), (-35, -5), (-39, -15), (-48, -25), (-58, -38), (-66, -46), (-72, -52), (-75, -40), (-71, -20), (-81, -5)],   # Sudamérica
    [(-10, 36), (-9, 43), (-1, 48), (5, 52), (10, 58), (25, 70), (60, 70), (100, 77), (140, 72), (170, 68), (165, 60), (140, 52), (130, 42), (122, 30),
     (110, 20), (105, 10), (100, 2), (95, 16), (80, 8), (72, 20), (60, 25), (48, 30), (35, 36), (27, 37), (15, 38), (8, 40), (-5, 36)],    # Eurasia
    [(-17, 21), (-10, 35), (10, 37), (32, 31), (43, 12), (51, 12), (40, -5), (40, -15), (33, -27), (20, -35), (13, -20), (9, -1), (-8, 5), (-17, 14)],   # África
    [(114, -22), (130, -12), (142, -11), (153, -27), (146, -39), (135, -35), (115, -34)],                                               # Australia
]
LAT_MAX, LAT_MIN = 80.0, -56.0
HOME = ("Los Cabos", -109.9, 22.89)
CITIES = [("Frankfurt", 8.7, 50.1), ("São Paulo", -46.6, -23.5), ("Singapur", 103.8, 1.3), ("Tokio", 139.7, 35.7), ("Sídney", 151.2, -33.9),
          ("Ciudad del Cabo", 18.4, -33.9), ("Dubái", 55.3, 25.2), ("Londres", -0.1, 51.5), ("Nueva York", -74.0, 40.7), ("Reikiavik", -21.9, 64.1),
          ("Mumbai", 72.9, 19.1), ("Seúl", 127.0, 37.6)]

def _inside(x, y, poly):
    ins = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: ins = not ins
        j = i
    return ins

_CACHE = {}
def land(cols, rows):
    k = (cols, rows)
    if k not in _CACHE:
        g = []
        for r in range(rows):
            lat = LAT_MAX - (r + 0.5) * (LAT_MAX - LAT_MIN) / rows; row = []
            for c in range(cols):
                lon = -180 + (c + 0.5) * 360 / cols
                row.append(any(_inside(lon, lat, p) for p in _POLYS))
            g.append(row)
        _CACHE[k] = g
    return _CACHE[k]

def cell(lon, lat, cols, rows):
    c = int((lon + 180) / 360 * cols); r = int((LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * rows)
    return max(0, min(cols - 1, c)), max(0, min(rows - 1, r))

def route(a, b, n=40):
    """Curva (arco) entre dos celdas."""
    (x0, y0), (x1, y1) = a, b; dist = math.hypot(x1 - x0, y1 - y0); lift = max(2, dist * 0.28)
    pts = []
    for i in range(n + 1):
        t = i / n; x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t - math.sin(math.pi * t) * lift
        p = (int(round(x)), int(round(y)))
        if not pts or pts[-1] != p: pts.append(p)
    return pts

def animate(target_idx, title, subtitle, cols, rows, C, margin=0, sleep=time.sleep, out=sys.stdout):
    """C = dict de colores ANSI: land, home, route, target, text, dim, frame, reset."""
    g = land(cols, rows); name, tlon, tlat = CITIES[target_idx % len(CITIES)]
    home = cell(HOME[1], HOME[2], cols, rows); tgt = cell(tlon, tlat, cols, rows); path = route(home, tgt)
    pad = " " * margin; R = C["reset"]; total = rows + 4
    ip = f"10.{13 + target_idx % 7}.{37 + target_idx % 50}.{(target_idx * 7) % 250 + 2}"

    def frame(sweep=None, ring=0, upto=0, tpulse=0, status="", head=True):
        ov = {}
        for k, (x, y) in enumerate(path[:upto]): ov[(x, y)] = (C["route"], "•")
        if upto and head and upto < len(path): ov[path[upto - 1]] = (C["route"], "▶")
        if ring:
            for dx in range(-ring, ring + 1):
                for dy in (-ring // 2, ring // 2):
                    if abs(dx) == ring or dy: ov[(home[0] + dx, home[1] + dy)] = (C["home"], "○") if (abs(dx) == ring) or (abs(dy) == ring // 2 and ring > 1) else ov.get((home[0] + dx, home[1] + dy), (None, None))
        ov[home] = (C["home"], "◉")
        if tpulse: ov[tgt] = (C["target"], "◉" if tpulse % 2 else "◎")
        lines = [f"{pad}{C['frame']}╭{'─' * (cols + 2)}╮{R}"]
        for y in range(rows):
            s = []
            for x in range(cols):
                if (x, y) in ov and ov[(x, y)][0]: s.append(f"{ov[(x, y)][0]}{ov[(x, y)][1]}{R}")
                elif sweep is not None and x == sweep: s.append(f"{C['home']}│{R}")
                elif sweep is not None and x > sweep: s.append(" ")
                elif g[y][x]: s.append(f"{C['land']}·{R}")
                else: s.append(" ")
            lines.append(f"{pad}{C['frame']}│{R} {''.join(s)} {C['frame']}│{R}")
        lines.append(f"{pad}{C['frame']}╰{'─' * (cols + 2)}╯{R}")
        lines.append(f"{pad} {C['text']}{status[:cols + 2]:<{cols + 2}}{R}")
        lines.append(f"{pad} {C['dim']}{subtitle[:cols + 2]:<{cols + 2}}{R}")
        return lines

    def show(lines, first=False):
        if not first: out.write(f"\x1b[{total}A")
        out.write("\n".join(l + "\x1b[K" for l in lines) + "\n"); out.flush()

    first = True
    for sw in range(0, cols, 4):                                    # 1) barrido del mapa
        show(frame(sweep=sw, status=f"▸ {title} · cargando mapa de red…"), first); first = False; sleep(0.025)
    for ring in (1, 2, 3, 2):                                       # 2) pulso en tu ubicación
        show(frame(ring=ring, status=f"◉ Origen: {HOME[0]} (tú) · enlace cifrado"), first); sleep(0.09)
    step = max(1, len(path) // 18)
    for up in range(1, len(path) + step, step):                     # 3) la ruta salta hacia el objetivo
        show(frame(upto=min(up, len(path)), status=f"▶ Saltos de red… {min(100, int(up / len(path) * 100)):>3}%"), first); sleep(0.05)
    for k in range(1, 6):                                           # 4) objetivo fijado
        show(frame(upto=len(path), tpulse=k, head=False, status=f"◎ OBJETIVO: nodo {ip} · {name}"), first); sleep(0.12)


def render(markers, cols, rows, C, margin=0, current=None):
    """Mapa estático con misiones. markers = [(índice_de_ciudad, etiqueta, estado)] con estado 'done' | 'todo'.
    current = índice de la misión recomendada (se dibuja con ruta desde casa). Devuelve la lista de líneas."""
    g = land(cols, rows); home = cell(HOME[1], HOME[2], cols, rows); ov = {}; pad = " " * margin; R = C["reset"]
    for ci, lab, st in markers:
        _, lon, lat = CITIES[ci % len(CITIES)]; ov[cell(lon, lat, cols, rows)] = (C["done"] if st == "done" else C["target"] if st == "cur" else C["text"], lab[:1])
    for ci, lab, st in markers:
        if st == "cur":
            _, lon, lat = CITIES[ci % len(CITIES)]
            for p in route(home, cell(lon, lat, cols, rows))[1:-1]:
                if p not in ov: ov[p] = (C["route"], "·")
    ov[home] = (C["home"], "◉")
    lines = [f"{pad}{C['frame']}╭{'─' * (cols + 2)}╮{R}"]
    for y in range(rows):
        s = []
        for x in range(cols):
            if (x, y) in ov: s.append(f"{ov[(x, y)][0]}{ov[(x, y)][1]}{R}")
            elif g[y][x]: s.append(f"{C['land']}·{R}")
            else: s.append(" ")
        lines.append(f"{pad}{C['frame']}│{R} {''.join(s)} {C['frame']}│{R}")
    lines.append(f"{pad}{C['frame']}╰{'─' * (cols + 2)}╯{R}")
    return lines
