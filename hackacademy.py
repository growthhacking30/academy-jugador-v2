#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GROWTHHACKING 3.0 ACADEMY  ·  v4  ·  Parrot OS Edition
Laboratorio educativo 100 % simulado (red ficticia 10.13.37.0/24).
El alumno escribe cada comando; nada se automatiza.
"""
import threading
import os, sys, re, time, json, random, shutil, subprocess as _sp, hashlib, unicodedata, getpass, math, textwrap, hmac, base64, secrets as _secrets


class _SafeSubprocess:
    """Todo proceso hijo (play-audio, termux-vibrate, termux-notification, tts…) se lanza SIN acceso al teclado:
    así nunca puede robar las pulsaciones ni cerrar/alterar la entrada del juego."""
    PIPE, DEVNULL, STDOUT = _sp.PIPE, _sp.DEVNULL, _sp.STDOUT
    TimeoutExpired, CalledProcessError = _sp.TimeoutExpired, _sp.CalledProcessError
    _kids = []
    class _Nada:
        """Proceso «vacío» cuando se omite una llamada a termux-api por haber demasiadas a la vez."""
        returncode = 0; pid = 0
        def poll(self): return 0
        def wait(self, *a, **k): return 0
        def terminate(self): pass
        kill = terminate
    @classmethod
    def reap(cls):
        """Recoge los procesos terminados (evita zombis: Android mata Termux con señal 9 si se acumulan procesos)."""
        cls._kids = [p for p in cls._kids if p.poll() is None]
        return cls._kids
    @classmethod
    def Popen(cls, *a, **k):
        k.setdefault("stdin", _sp.DEVNULL); k.setdefault("start_new_session", True)
        vivos = cls.reap(); cmd = a[0] if a else k.get("args")
        if isinstance(cmd, (list, tuple)) and cmd and str(cmd[0]).startswith("termux-") and cmd[0] not in ("termux-tts-speak", "termux-media-player", "termux-wake-lock", "termux-wake-unlock") \
                and sum(1 for p in vivos if getattr(p, "_api", False)) >= 3:
            return cls._Nada()                                  # máximo 3 llamadas a termux-api a la vez
        p = _sp.Popen(*a, **k); p._api = isinstance(cmd, (list, tuple)) and bool(cmd) and str(cmd[0]).startswith("termux-"); cls._kids.append(p); return p
    @staticmethod
    def run(*a, **k):
        k.setdefault("stdin", _sp.DEVNULL); return _sp.run(*a, **k)
subprocess = _SafeSubprocess()
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rutas as RT
MOVIDOS = RT.migrar()          # ordena en carpetas los archivos sueltos de versiones anteriores
def asset(name): return RT.asset(name)

try:
    import readline  # historial y flechas en el prompt
except ImportError:
    pass
try:
    import requests
except ImportError:
    requests = None
try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

sys.path.insert(0, HERE)
try:
    from levels import MODULES, LEVELS, TOOLS, CHARS, ORDER, MODULE_LENS, MODULE_ICON, LEVEL_ICON, BADGE_ICON, UI_ICON
except Exception as e:
    print(f"⚠ Error cargando levels.py: {e}"); sys.exit(1)
from vm import VM, lab_ip, LAB_PASSWORD, BLOCK
from lab_backend import resolve_real, RealShell
import story as ST
import phone as PH
class _Falta:
    """Módulo opcional que no está en la carpeta: el juego arranca igual y avisa solo si usas esa función."""
    def __init__(self, nombre): self.nombre = nombre
    def __getattr__(self, k): return lambda *a, **kw: None
FALTAN = []
FALTAN_WHY = {}          # el motivo real (clase de excepción + mensaje) por si el archivo SÍ está en la carpeta pero no se puede importar
def _opcional(nombre, attrs=()):
    try: m = __import__(nombre)
    except Exception as e:                                        # no solo ImportError: un error de sintaxis, de codificación o una dependencia interna también deben avisar, no tumbar el juego
        FALTAN.append(nombre + ".py"); FALTAN_WHY[nombre + ".py"] = f"{type(e).__name__}: {e}"
        try:
            with open(os.path.join(RT.LOGS, "error_log.txt"), "a", encoding="utf-8") as f:
                f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] no se pudo importar {nombre}.py: {type(e).__name__}: {e}\n")
        except Exception: pass
        return _Falta(nombre)
    faltan_attrs = [a for a in attrs if not hasattr(m, a)]
    if faltan_attrs:                                                # el import funcionó, pero es otro archivo con ese nombre o una versión vieja sin estas funciones
        FALTAN.append(nombre + ".py"); VIEJOS.append(nombre + ".py")
        FALTAN_WHY[nombre + ".py"] = f"le falta {', '.join(faltan_attrs)} · Python lo cargó desde: {getattr(m, '__file__', '?')}"
        return _Falta(nombre)
    return m
VIEJOS = []
MAP = _opcional("mapa", ("CITIES", "render", "animate")); MH = _opcional("mapa_html", ("build",)); BF = _opcional("bigfont"); GQ = _opcional("groq_ai"); PI = _opcional("padrino_ia", ("consult", "greeting", "DESPEDIDAS")); TN = _opcional("tailnet", ("load", "add", "refresh", "device_secret")); PRA = _opcional("practica", ("MAQUINAS", "estado_todas")); CV = _opcional("cve", ("FICHAS", "SEGMENTOS", "estado", "desbloqueada")); AS = _opcional("audiosim"); EL = _opcional("eleven"); CO = _opcional("constancia"); CB = _opcional("cerebro", ("build",)); DH = _opcional("dashboard_html", ("build",))
def _falta(que, mod):
    if mod in FALTAN:
        why = FALTAN_WHY.get(mod)
        what = (f"está desactualizado o es otro archivo con ese nombre ({why})" if mod in VIEJOS else f"no se pudo cargar ({why})") if why else "falta"
        print(f"\n  {YELLOW}⚠ El archivo {BOLD}{mod}{R}{YELLOW} {what} en tu carpeta del juego; lo necesito para usar {que}.{R}\n  {GREY}Copia la versión nueva junto a hackacademy.py (reemplaza el anterior; no se instala con pip).{R}" +
              (f"\n  {GREY}Si el archivo SÍ está ahí: revisa el nombre exacto (minúsculas, sin espacios), que esté en esta misma carpeta, y borra cualquier carpeta __pycache__ vieja.{R}" if why else ""))
        return True
    return False
ST.NPC["ia"] = {"name": "Copiloto-IA", "role": "Groq · LLM real", "icon": "🤖", "color": 141}
from numeros import hablar
LEVEL_BY_ID = {l['id']: l for l in LEVELS}
TOOLS.update({
    "cd": ("Cambia de directorio.", ["cd carpeta", "cd ..   → sube un nivel", "cd ~    → vuelve a tu casa"]),
    "head": ("Muestra las primeras líneas.", ["head -n 5 archivo"]),
    "tail": ("Muestra las últimas líneas.", ["tail -n 5 archivo"]),
    "wc": ("Cuenta líneas/palabras.", ["wc -l archivo"]),
    "sort": ("Ordena líneas.", ["sort archivo", "sort -rn  → numérico, de mayor a menor"]),
    "uniq": ("Agrupa líneas repetidas contiguas.", ["uniq -c  → cuenta repetidos (ordena antes con sort)"]),
    "ssh": ("Acceso remoto seguro. En el lab: ssh usuario@web01 (la clave de auditoría está en notas.txt).", ["ssh usuario@web01", "exit  → cierra la sesión remota"]),
    "ps": ("Procesos en ejecución.", ["ps aux"]), "echo": ("Imprime texto.", ["echo -n 'texto' | sha256sum"]),
    "history": ("Historial de comandos de la sesión.", ["history"]),
})

# ══════════════════════════════════════════════════════════════════
# COLORES, ANCHO, UTILIDADES
# ══════════════════════════════════════════════════════════════════
def fg(n): return f'\033[38;5;{n}m'
R, BOLD, DIM, ITALIC = '\033[0m', '\033[1m', '\033[2m', '\033[3m'
GREEN, RED, YELLOW = fg(46), fg(196), fg(226)
CYAN, WHITE, GREY = fg(51), fg(255), fg(245)
ORANGE, PURPLE, DARK = fg(208), fg(135), fg(238)

try: W = shutil.get_terminal_size().columns
except Exception: W = 44
W = max(40, min(W, 96))

try: COLS = shutil.get_terminal_size().columns
except Exception: COLS = W
MARGIN = max(0, (COLS - W) // 2)                 # centra todo el contenido en terminales anchas
import builtins as _bi
def print(*a, sep=' ', end='\n', **k):
    txt = sep.join(str(x) for x in a)
    if MARGIN: txt = '\n'.join((' ' * MARGIN + l) if l else l for l in txt.split('\n'))
    _bi.print(txt, end=end, **k)
def input(prompt=""): return _bi.input(' ' * MARGIN + prompt)

SPEED = float(os.environ.get("GH_SPEED", "1"))   # 0 = sin esperas (tests)
def nap(s): time.sleep(max(0, s) * SPEED)

def refresh_size():
    """Recalcula el ancho útil (el teclado, girar la pantalla o redimensionar cambian el tamaño de la terminal)."""
    global W, COLS, MARGIN
    try: COLS = shutil.get_terminal_size().columns
    except Exception: pass
    W = max(40, min(COLS, 96)); MARGIN = max(0, (COLS - W) // 2)

def clear():
    """Pantalla totalmente limpia: borra la vista Y el historial de desplazamiento, para que nada quede debajo ni encima."""
    refresh_size()
    sys.stdout.write("\033[0m\033[2J\033[3J\033[H"); sys.stdout.flush()
def strip_ansi(s): return re.sub(r'\033\[[0-9;?]*[a-zA-Z]', '', s)
def _cw(ch):
    if ord(ch) in (0x200D, 0xFE0F) or unicodedata.combining(ch): return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
def vlen(s): return sum(_cw(c) for c in strip_ansi(s))          # ancho real en pantalla
ICONS_ON = os.environ.get("GH_ICONS", "1") != "0"                # GH_ICONS=0 desactiva los emojis
def ic(e, sep=" "): return (e + sep) if (ICONS_ON and e) else ""
def rl(s): return re.sub(r'(\033\[[0-9;]*m)', '\001\\1\002', s)
def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').strip()

def _cfg(k, d=True):
    try: return PROFILE.get('settings', {}).get(k, d)
    except NameError: return d

def haptics_available(): return bool(shutil.which("termux-vibrate")) or bool(shutil.which("termux-notification"))

def vibrate_notif(pattern_ms):
    """Vibración por notificación (plan B si termux-vibrate no funciona): la notificación trae su propio patrón y se retira sola."""
    if not shutil.which("termux-notification"): return
    pat = ",".join(str(int(x)) for x in ([0] + list(pattern_ms)))
    try:
        subprocess.Popen(["termux-notification", "--id", "gh_vib", "--title", "📳", "--content", "…", "--priority", "max", "--vibrate", pat,
                          "--icon", "vibration"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import threading
        def rm():
            time.sleep(sum(pattern_ms) / 1000 + 1.5)
            try: subprocess.Popen(["termux-notification-remove", "gh_vib"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception: pass
        threading.Thread(target=rm, daemon=True).start()
    except Exception: pass

def vibrate(ms=50, force=True):
    """Vibra el móvil (Termux:API). Con -f vibra aunque el teléfono esté en silencio. Respeta Ajustes → Vibración."""
    if not _cfg('vibrate') or SPEED == 0 or not haptics_available(): return
    if _cfg('vib_notif', False) or not shutil.which("termux-vibrate"): vibrate_notif([ms]); return
    try: subprocess.Popen(["termux-vibrate", "-d", str(int(ms)), "-f"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception: pass

def vibrate_pattern(pattern, gap=220):
    """Patrón de vibración en segundo plano: [600, 600] = dos pulsos largos."""
    if not _cfg('vibrate') or SPEED == 0 or not haptics_available(): return
    import threading
    if _cfg('vib_notif', False) or not shutil.which("termux-vibrate"):
        seq = []
        for ms in pattern: seq += [ms, gap]
        vibrate_notif(seq[:-1]); return
    def run():
        for ms in pattern:
            vibrate(ms); time.sleep((ms + gap) / 1000)
    threading.Thread(target=run, daemon=True).start()

def center(text, width=None):
    width = width or W
    return ' ' * max(0, (width - vlen(text)) // 2) + text

def wrap(text, width=None):
    width = width or (W - 2)
    lines, cur = [], ''
    for w in text.split():
        if vlen(cur) + vlen(w) + 1 <= width: cur = (cur + ' ' + w).strip()
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines or ['']

def typewrite(text, delay=0.012, color=WHITE):
    sys.stdout.write(' ' * MARGIN + color)
    for ch in text:
        sys.stdout.write(ch); sys.stdout.flush(); nap(delay)
    sys.stdout.write(R + "\n")

def box(title, lines, color=PURPLE):
    bw = W - 2; inner = bw - 4
    tt = f" {title} " if title else ""
    out = [f"  {color}╭─{BOLD}{tt}{R}{color}{'─' * max(0, bw - 3 - vlen(tt))}╮{R}"]
    for l in lines:
        parts = [l] if vlen(l) <= inner else wrap(strip_ansi(l), inner)
        for p in parts:
            pad = ' ' * max(0, inner - vlen(p))
            out.append(f"  {color}│{R} {p}{pad} {color}│{R}")
    out.append(f"  {color}╰{'─' * (bw - 2)}╯{R}")
    print("\n".join(out))

def big_print(text, color=WHITE, indent=2, maxlines=None):
    """Imprime texto en letras grandes (3 filas por línea). Sin bigfont.py no hace nada."""
    if "bigfont.py" in FALTAN: print(f"{' ' * indent}{color}{BOLD}{text}{R}"); return
    ls = BF.wrap("".join(c for c in BF.clean(text) if c in BF.G), W - indent - 4)[:maxlines]
    for l in ls:
        for row in BF.render(l, color, R): print(f"{' ' * indent}{row}")
        print()

def header(text, color=YELLOW, subtitle=None):
    clear()
    if _cfg('big', False) and "bigfont.py" not in FALTAN:
        print(f"\n  {color}{BOLD}{'═' * (W - 2)}{R}"); big_print(text, color + BOLD, 3, 2)
        if subtitle: print(f"  {GREY}{ITALIC} {subtitle}{R}")
        print(f"  {color}{BOLD}{'═' * (W - 2)}{R}\n"); return
    print(f"\n  {color}{BOLD}{'═' * (W - 2)}{R}")
    print(f"  {color}{BOLD} {text}{R}")
    if subtitle: print(f"  {GREY}{ITALIC} {subtitle}{R}")
    print(f"  {color}{BOLD}{'═' * (W - 2)}{R}\n")

def bar(frac, n=12, color=GREEN):
    k = int(round(max(0, min(1, frac)) * n))
    return f"{color}{'█' * k}{GREY}{'░' * (n - k)}{R}"

def progress_bar(label, total=15, duration=1.0, color=GREEN):
    print()
    for i in range(total + 1):
        sys.stdout.write(f"\r{' ' * MARGIN}  {WHITE}{label[:14]:<14}{R} {bar(i / total, total, color)} {YELLOW}{int(i / total * 100):>3}%{R}")
        sys.stdout.flush(); nap(duration / total)
    print("\n")

def glitch_effect():
    for _ in range(2):
        line = ''.join(random.choice('░▒▓█01!@#$') for _ in range(W - 4))
        print(f"  {DIM}{GREEN}{line}{R}", end='\r'); nap(0.05)
    print(" " * W, end='\r'); nap(0.1)

BACK_WORDS = ("", "0", "b", "back", "volver", "atras", "atrás", "salir", "exit")
def is_back(o): return (o or "").strip().lower() in BACK_WORDS
def back_line(extra=""):
    print(f"  {YELLOW}[0]{R} {WHITE}⬅ Volver{R}{extra}")

def pause(msg="ENTER para continuar..."):
    try: input(f"  {DIM}{msg}{R}")
    except EOFError: log_event("EOF en pause")
    except KeyboardInterrupt: print()

# ══════════════════════════════════════════════════════════════════
# IMAGEN, GIF Y SONIDO
# ══════════════════════════════════════════════════════════════════
def img_to_ansi(img, tw, pad=2):
    ar = img.height / img.width
    th = max(2, int(tw * ar)); th -= th % 2
    img = img.convert('RGB').resize((tw, th), Image.LANCZOS)
    px = img.load(); rows = []
    for y in range(0, th, 2):
        row = " " * pad
        for x in range(tw):
            r1, g1, b1 = px[x, y]; r2, g2, b2 = px[x, y + 1]
            row += f"\033[38;2;{r1};{g1};{b1}m\033[48;2;{r2};{g2};{b2}m▀"
        rows.append(row + "\033[0m")
    return rows

def _chafa(variants, path):
    """Prueba chafa con distintas opciones (cada versión acepta unas distintas). True si alguna funcionó."""
    if not shutil.which("chafa"): return False
    for opts in variants:
        try:
            r = subprocess.run(["chafa"] + opts + [path], stderr=subprocess.DEVNULL)
            if r.returncode == 0: return True
        except Exception: continue
    return False

def term_rows():
    try: return shutil.get_terminal_size((80, 24)).lines
    except Exception: return 24

IMG_RESERVED = 5          # filas ocupadas por texto fijo (banner, pie) que NO se deben borrar
def fit_box(tw=None):
    """Caja (cols x filas) para que la imagen quepa entera, sin scroll ni pisar los textos fijos."""
    return min(tw or COLS, COLS), max(6, term_rows() - IMG_RESERVED)

def region_clear(top):
    """Borra solo desde la fila `top` hacia abajo: los textos fijos de arriba se conservan."""
    sys.stdout.write(f"\033[{top};1H\033[J"); sys.stdout.flush()

FALLBACKS = {"python-hack.gif": ["intro.gif"], "academy .gif": ["academy.gif", "academy_.gif"]}

def print_real_image(name, tw=None, secs=4.0):
    """Imagen estática (jpg/png) o GIF animado. Acepta nombres relativos a la carpeta del programa."""
    path = name if os.path.isabs(name) else asset(name)
    if not os.path.exists(path):
        alt = next((asset(x) for x in FALLBACKS.get(name, []) if os.path.exists(asset(x))), None)
        if not alt: return False
        path = alt
    if path.lower().endswith(".gif"): return play_gif(path, secs)
    tw, th = fit_box(tw); sz = f"{tw}x{th}"
    if _chafa([["--size", sz, "--align", "mid,top", "--symbols", "braille", "--dither", "none", "--optimize", "9", "--animate", "off"],
               ["--size", sz, "--align", "mid,top", "--animate", "off"], ["--size", sz, "--animate", "off"], ["--size", sz]], path): return True
    if not HAS_PIL: return False
    try:
        im = Image.open(path); tw = max(8, min(tw, int(th * 2 * im.width / im.height)))
        sys.stdout.write("\n".join(img_to_ansi(im, tw, (COLS - tw) // 2)) + "\n"); sys.stdout.flush(); return True
    except Exception: return False

def play_gif(path, secs=4.0):
    """Reproduce un GIF animado en la terminal (chafa o PIL)."""
    if not os.path.exists(path): return False
    tw, th = fit_box(); sz = f"{tw}x{th}"
    if _chafa([["--size", sz, "--align", "mid,top", "--symbols", "braille", "--animate", "on", "--duration", str(secs)],
               ["--size", sz, "--align", "mid,top", "--animate", "on", "--duration", str(secs)],
               ["--size", sz, "--symbols", "braille", "--animate", "on", "--duration", str(secs)],
               ["--size", sz, "--animate", "on", "--duration", str(secs)]], path):
        sys.stdout.write("\033[?25h\n"); sys.stdout.flush(); return True
    if not HAS_PIL: return False
    try:
        from PIL import ImageSequence
        img = Image.open(path); frames, delays = [], []
        tw = max(8, min(tw, int(th * 2 * img.width / img.height)))
        for fr in ImageSequence.Iterator(img):
            frames.append(img_to_ansi(fr.copy(), tw, (COLS - tw) // 2)); delays.append(max(0.04, fr.info.get('duration', 80) / 1000))
            if len(frames) >= 24: break
        n = len(frames[0]); end = time.time() + secs * (1 if SPEED else 0); first = True
        sys.stdout.write("\033[?25l")
        try:
            while True:
                for fr, d in zip(frames, delays):
                    if not first: sys.stdout.write(f"\033[{n}F")
                    sys.stdout.write("\n".join(fr) + "\n"); sys.stdout.flush(); first = False
                    time.sleep(d * SPEED)
                    if time.time() >= end: raise StopIteration
        except StopIteration: pass
        sys.stdout.write("\033[?25h")
        return True
    except Exception:
        sys.stdout.write("\033[?25h"); return False

_SND = {"proc": None, "name": None}
def player_cmds(path):
    """Reproductores disponibles, el preferido (el que funcionó en el diagnóstico) primero."""
    if os.path.exists('/data/data/com.termux'):
        c = [["play-audio", path], ["mpv", "--no-video", "--really-quiet", path], ["termux-media-player", "play", path],
             ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path], ["play", "-q", path]]
    else:
        c = [["paplay", path], ["aplay", "-q", path], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path], ["play", "-q", path], ["afplay", path]]
    if not path.lower().endswith(".wav"): c = [x for x in c if x[0] not in ("paplay", "aplay")]
    ok = [x for x in c if shutil.which(x[0])]; pref = _cfg('player', None)
    return sorted(ok, key=lambda x: x[0] != pref)

def gain_wav(name, gain):
    """Copia del .wav a otro volumen (0-1). Soporta PCM de 8, 16 y 24 bits, mono o estéreo. Si falla devuelve el original."""
    try:
        import wave, array
        src = asset(name); dst_name = f"{os.path.splitext(name)[0]}_v{int(round(gain * 100))}.wav"; dst = asset(dst_name)
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src): return dst_name
        with wave.open(src, "rb") as w:
            prm = w.getparams(); fr = w.readframes(w.getnframes())
        sw = prm.sampwidth
        if sw == 1: out = bytes(max(0, min(255, int(128 + (x - 128) * gain))) for x in fr)
        elif sw == 2:
            a_ = array.array("h"); a_.frombytes(fr[:len(fr) - len(fr) % 2])
            if sys.byteorder == "big": a_.byteswap()
            a_ = array.array("h", (int(x * gain) for x in a_))
            if sys.byteorder == "big": a_.byteswap()
            out = a_.tobytes()
        elif sw == 3:
            buf = bytearray()
            for i in range(0, len(fr) - 2, 3):
                v = int.from_bytes(fr[i:i + 3], "little", signed=True); buf += int(v * gain).to_bytes(3, "little", signed=True)
            out = bytes(buf)
        else: return name
        with wave.open(dst, "wb") as o:
            o.setparams(prm); o.writeframes(out)
        return dst_name
    except Exception: return name

INTRO_GAIN = 0.30                      # volumen del sonido inicial (30 %)

def _vol_flags(cmd, gain):
    """Segunda capa: si el reproductor admite volumen propio, también se le pide."""
    n = cmd[0]
    if n == "mpv": return cmd[:1] + [f"--volume={int(gain * 100)}"] + cmd[1:]
    if n == "ffplay": return cmd[:1] + ["-volume", str(int(gain * 100))] + cmd[1:]
    if n == "play": return cmd[:1] + ["-v", f"{gain:.2f}"] + cmd[1:]
    if n == "paplay": return cmd[:1] + [f"--volume={int(gain * 65536)}"] + cmd[1:]
    return cmd

def play_sound(name="intro.wav", force=False, gain=None):
    """Sonido en segundo plano con el mejor reproductor disponible. Respeta Ajustes → Sonido. gain = volumen relativo (0.5 = 50 %)."""
    if gain and gain < 1: name = gain_wav(name, gain)
    path = asset(name)
    if not os.path.exists(path) or SPEED == 0 or (not force and not _cfg('sound')): return None
    for c in player_cmds(path):
        try:
            if gain and gain < 1 and path.endswith(f"_v{int(round(gain * 100))}.wav") is False: c = _vol_flags(c, gain)   # el .wav ya trae el volumen; si no pudo crearse, pide volumen al reproductor
            _SND["proc"] = subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); _SND["name"] = c[0]
            return _SND["proc"]
        except Exception: continue
    return None

def stop_sound():
    try:
        if _SND.get("name") == "termux-media-player": subprocess.Popen(["termux-media-player", "stop"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif _SND["proc"] and _SND["proc"].poll() is None: _SND["proc"].terminate()
    except Exception: pass

# ── Voces de las llamadas (ElevenLabs u otras): carpeta voz/, opcional. Si falta un archivo, el juego sigue sin él. ──
VOICE_DIR = RT.VOCES
_VOICE = {"proc": None}
def voice_file(base):
    for ext in (".mp3", ".wav", ".ogg", ".opus", ".m4a"):
        p = os.path.join(VOICE_DIR, base + ext)
        if os.path.isfile(p): return p
    return None

def tts_available(): return bool(_tts_bin())

# Modelo de voz Piper (neuronal, mucho más fluido que espeak/festival). Se busca en audio/voces/tts/ y
# se instala/descarga con instalar.sh; si no está, el juego sigue con la cadena de respaldo de siempre.
_PIPER_DIR = os.path.join(RT.VOCES, "tts")
def _piper_model():
    """Ruta al primer modelo .onnx (+ .onnx.json) de Piper en español que encuentre, o None si no hay."""
    try:
        for f in sorted(os.listdir(_PIPER_DIR)):
            if f.endswith(".onnx") and os.path.isfile(os.path.join(_PIPER_DIR, f + ".json")):
                return os.path.join(_PIPER_DIR, f)
    except Exception: pass
    return None

def _piper_available(): return bool(shutil.which("piper")) and bool(_piper_model())

_TTS_BINS = ("termux-tts-speak", "espeak-ng", "espeak", "festival")
def _tts_bin():
    """Primer motor de voz sintética disponible: piper (si hay modelo) → termux-tts-speak (Android) → espeak-ng/espeak/festival (Linux/Parrot OS)."""
    if _piper_available(): return "piper"
    for b in _TTS_BINS:
        if shutil.which(b): return b
    return None

def _tts_cmd(bin_, text, pitch=1.0):
    """Arma el comando del motor de voz disponible. Todos bloquean hasta terminar de hablar (necesario para medir la duración)."""
    t = hablar(text)
    if bin_ == "termux-tts-speak": return ["termux-tts-speak", "-s", "MUSIC", "-l", "es", "-n", "MX", "-p", f"{pitch:.2f}", "-r", "1.0", t]
    pit = str(max(0, min(99, int(50 * pitch))))                        # 0-99, 50 = normal
    # es-mx necesita el paquete mbrola (casi nunca instalado) y cae en un genérico sin avisar; es-419 sí viene con espeak-ng/espeak.
    if bin_ == "espeak-ng": return ["espeak-ng", "-v", "es-419", "-p", pit, "-s", "150", t]
    if bin_ == "espeak": return ["espeak", "-v", "es-419", "-p", pit, "-s", "150", t]
    if bin_ == "festival": return ["festival", "--tts"]                 # el texto se le manda por stdin (ver play_voice)
    if bin_ == "piper": return None                                     # piper se arma y corre aparte (ver _piper_run)
    return None

def _piper_run(text):
    """Sintetiza con Piper (motor neuronal) a un .wav temporal y devuelve su ruta, o None si falla."""
    model = _piper_model()
    if not model: return None
    try:
        os.makedirs(_PIPER_DIR, exist_ok=True)
        out = os.path.join(_PIPER_DIR, f"_tmp_{os.getpid()}_{int(time.time() * 1000) % 100000}.wav")
        p = subprocess.run(["piper", "--model", model, "--output_file", out], input=hablar(text).encode("utf-8", "ignore"),
                            stdin=None, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        if p.returncode == 0 and os.path.isfile(out) and os.path.getsize(out) > 44: return out
    except Exception: pass
    return None

def _synth_segment(text, out_path):
    """Sintetiza un trozo suelto de texto (p.ej. solo un nombre) a `out_path` con el motor de respaldo
    disponible — piper, o si no espeak-ng/espeak/festival —, para pegarlo junto a trozos de ElevenLabs
    cuando ese trozo no está en caché ni hay clave para pedirlo. True si lo logró."""
    bin_ = _tts_bin()
    if bin_ == "piper":
        wav = _piper_run(text)
        if wav:
            try:
                shutil.move(wav, out_path); return True
            except Exception:
                return False
        bin_ = next((b for b in _TTS_BINS if shutil.which(b)), None)
    try:
        if bin_ in ("espeak-ng", "espeak"):
            p = subprocess.run([bin_, "-v", "es-419", "-p", "50", "-s", "150", "-w", out_path, hablar(text)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            return p.returncode == 0 and os.path.isfile(out_path)
        if bin_ == "festival" and shutil.which("text2wave"):
            p = subprocess.run(["text2wave", "-o", out_path], input=hablar(text).encode("utf-8", "ignore"),
                                stdin=None, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            return p.returncode == 0 and os.path.isfile(out_path)
    except Exception:
        pass
    return False                                       # termux-tts-speak no deja escribir a archivo: sin respaldo aquí para ese caso

def el_on(): return 'eleven.py' not in FALTAN and bool(EL.get_key()) and _cfg('el') and _cfg('sound')

class _Timed:
    """Proceso simulado para reproductores que devuelven al instante (termux-media-player): «vive» lo que dura el audio."""
    returncode = 0; pid = 0
    def __init__(self, dur): self.end = time.time() + dur
    def poll(self): return None if time.time() < self.end else 0
    def wait(self, *a, **k):
        while self.poll() is None: time.sleep(0.1)
        return 0
    def terminate(self):
        self.end = 0
        try: _sp.Popen(["termux-media-player", "stop"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL, stdin=_sp.DEVNULL)
        except Exception: pass
    kill = terminate

def _audio_secs(path):
    try:
        import wave as _w
        with _w.open(path) as w: return w.getnframes() / float(w.getframerate())
    except Exception:
        try: return os.path.getsize(path) / 12000.0
        except Exception: return 6.0

def _spawn_audio(path):
    """Lanza el primer reproductor que de verdad arranque (si uno falla al instante, prueba el siguiente)."""
    for c in player_cmds(path):
        try:
            p = subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            if c[0] == "termux-media-player": _VOICE["proc"] = _Timed(_audio_secs(path)); return _VOICE["proc"]
            time.sleep(0.35)
            if p.poll() is not None and p.returncode not in (0, None): continue
            _VOICE["proc"] = p; return p
        except Exception: continue
    return None

def play_path(path):
    """Reproduce un .wav/.mp3 cualquiera en segundo plano y devuelve el proceso (o None)."""
    return _spawn_audio(path)

def play_voice(base, text=None, pitch=1.0, voice=None, fx=None):
    """Voz de una llamada/mensaje. Orden: audio propio en voz/ → ElevenLabs (caché) → voz del móvil. Devuelve el proceso o None.
    _VOICE['src'] dice qué se usó ('file', 'el', 'tts') y _VOICE['err'] por qué falló ElevenLabs."""
    _VOICE["src"] = None; _VOICE["err"] = None
    try:
        if SPEED == 0 or not _cfg('sound'): return None
        path = voice_file(base)
        if path:
            p = _spawn_audio(path)
            if p: _VOICE["src"] = "file"; return p
        if text and voice and "eleven.py" not in FALTAN and (el_on() or _cfg('sound')):     # biblioteca guardada: suena aunque no haya clave ni internet
            wp = (EL.get_wav_tmpl(text, voice, fx, net=el_on(), resolve=_tmpl_resolve, synth=_synth_segment)
                  if "{" in text else EL.get_wav(text, voice, fx, net=el_on()))
            if wp:
                p = play_path(wp)
                if p: _VOICE["src"] = "el"; return p
                _VOICE["err"] = "no hay reproductor de audio (pkg install mpv)"
            elif el_on(): _VOICE["err"] = EL.LAST_ERR.get("msg") or "ElevenLabs no respondió"
        if text and _cfg('tts'):
            if "{" in text: text = _T(text)                                          # respaldo del móvil: aquí sí hace falta el texto ya resuelto
            bin_ = _tts_bin()
            if bin_ == "piper":                                                   # motor neuronal: se sintetiza a archivo y se reproduce como cualquier audio
                wav = _piper_run(text)
                if wav:
                    p = play_path(wav)
                    if p: _VOICE["src"] = "tts"; return p
                bin_ = next((b for b in _TTS_BINS if shutil.which(b)), None)       # piper falló: cae a la cadena clásica
            if bin_:
                cmd = _tts_cmd(bin_, text, pitch)
                if bin_ == "festival":                                            # festival lee el texto por stdin, no como argumento
                    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    try: p.stdin.write(hablar(text).encode("utf-8", "ignore")); p.stdin.close()
                    except Exception: pass
                    _VOICE["proc"] = p; _VOICE["src"] = "tts"; return p
                _VOICE["proc"] = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); _VOICE["src"] = "tts"
                return _VOICE["proc"]
    except Exception as e:
        _VOICE["err"] = str(e)[:60]
    return None

def _pitch(key): return 0.85 + (sum(map(ord, key or "x")) % 9) * 0.05          # cada llamante, un tono distinto

def _mmss(sec): sec = max(0, int(sec)); return f"{sec // 60:02d}:{sec % 60:02d}"

def wait_voice(proc, maxs=45, t0=None):
    """Espera a que termine la voz (máx. maxs s) mostrando el contador de la llamada. Ctrl+C la corta."""
    if not proc: return
    try:
        import select
        end = time.time() + maxs
        while proc.poll() is None and time.time() < end:
            if t0 and _CALL["on"]:                               # escribir 0 / colgar + ENTER durante la voz cuelga
                try:
                    if select.select([sys.stdin], [], [], 0)[0]:
                        l = sys.stdin.readline().strip().lower()
                        if l in ("", "0", "h", "colgar", "x"): stop_voice(); raise _Hang()
                except _Hang: raise
                except Exception: pass
            if t0: sys.stdout.write(f"\r{' ' * MARGIN}  {GREEN}🔊 {''.join(random.choice('▁▂▃▄▅▆▇') for _ in range(10))}  ⏱ {_mmss(time.time() - t0)}{R}   "); sys.stdout.flush()
            time.sleep(0.25)
        if t0: sys.stdout.write("\r" + " " * (W + MARGIN) + "\r")
        if proc.poll() is None: stop_voice()
    except _Hang: raise
    except KeyboardInterrupt: stop_voice(); raise
    except Exception: stop_voice()

def _reap_all():
    """Recoge TODO proceso hijo terminado (zombis): Android mata Termux con señal 9 cuando se acumulan procesos."""
    try:
        _SafeSubprocess.reap()
        while os.waitpid(-1, os.WNOHANG)[0]: pass
    except Exception: pass

def proc_count():
    """Cuántos procesos tiene tu usuario (Termux). Android 12+ los limita (~32 en total para toda la app)."""
    try:
        uid = os.getuid(); return sum(1 for d in os.listdir("/proc") if d.isdigit() and os.stat(f"/proc/{d}").st_uid == uid)
    except Exception: return -1

def stop_voice():
    try:
        p = _VOICE.get("proc")
        if p and p.poll() is None:
            p.terminate()
            try: p.wait(timeout=1.0)
            except Exception:
                try: p.kill(); p.wait(timeout=1.0)
                except Exception: pass
    except Exception: pass
    _reap_all()


def sound_diagnostic():
    """Prueba cada reproductor con ring.wav y deja guardado el que SÍ suena."""
    path = asset("ring.wav"); PH.ensure_sounds(RT.SFX); cmds = player_cmds(path)
    if not cmds:
        box(ic("🔇") + "SIN REPRODUCTOR", [f"{WHITE}No hay ningún reproductor instalado.{R}", f"{YELLOW}En Termux:{R} {GREEN}pkg install play-audio{R} {DIM}(recomendado, sin apps extra){R}",
             f"{DIM}o: pkg install mpv   ·   o: pkg install termux-api + la app Termux:API{R}"], RED); pause(); return
    print(f"\n  {DIM}Sube el volumen MULTIMEDIA del teléfono (no el de timbre).{R}")
    for c in cmds:
        print(f"\n  {CYAN}▶ Probando {c[0]}…{R}")
        try:
            r = subprocess.run(c, capture_output=True, text=True, timeout=8)
            err = (r.stderr or r.stdout or "").strip().splitlines()
            print(f"  {GREY}código de salida: {r.returncode}{(' · ' + err[-1][:50]) if err else ''}{R}")
        except subprocess.TimeoutExpired: print(f"  {GREY}(sigue sonando o no responde){R}")
        except Exception as e: print(f"  {RED}error: {e}{R}"); continue
        if prompt_line("sonido", "~", "¿Lo oíste? (s/n)").lower().startswith("s"):
            _settings()['player'] = c[0]; save_profile(); print(f"  {GREEN}✓ Guardado: se usará {c[0]}.{R}"); pause(); return
    box(ic("❌") + "NO SE OYÓ NADA", [f"{WHITE}Prueba esto a mano en Termux:{R}", f"{GREEN}pkg install play-audio{R}", f"{GREEN}play-audio {os.path.basename(path)}{R}",
         f"{DIM}Revisa el volumen multimedia y que el teléfono no esté en modo «no molestar».{R}"], YELLOW); pause()

MR_TOP = 1
def matrix_rain(secs=2.5):
    cols = W - 4; drops = [random.randint(-12, 0) for _ in range(cols)]; end = time.time() + secs * (1 if SPEED else 0)
    h = 14; grid = [[' '] * cols for _ in range(h)]
    while time.time() < end:
        for x in range(cols):
            drops[x] += 1
            if 0 <= drops[x] < h: grid[drops[x]][x] = random.choice('01アイウエオ#$%')
            if drops[x] > h + random.randint(0, 10): drops[x] = random.randint(-8, 0);
        for y in range(h):
            for x in range(cols):
                if random.random() < 0.08: grid[y][x] = ' '
        sys.stdout.write(f"\033[{MR_TOP};1H" + "\n".join(' ' * MARGIN + "  " + DIM + GREEN + ''.join(r) + R for r in grid) + "\n"); sys.stdout.flush()
        nap(0.06)

# ══════════════════════════════════════════════════════════════════
# GRÁFICAS LINEALES (braille: 2x4 puntos por carácter)
# ══════════════════════════════════════════════════════════════════
_BR = {(0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (1, 0): 0x08, (1, 1): 0x10, (1, 2): 0x20, (0, 3): 0x40, (1, 3): 0x80}

def line_chart(title, labels, values, color=GREEN, unit="", height=10, fixed_max=None):
    n = len(values)
    if n == 0:
        print(f"  {GREY}(sin datos){R}"); return
    plot_w = max(16, W - 14); pw, ph = plot_w * 2, height * 4
    vmax = fixed_max or (max(values) * 1.1 or 1); vmin = 0
    grid = {}
    def dot(x, y):
        if 0 <= x < pw and 0 <= y < ph:
            k = (x // 2, y // 4); grid[k] = grid.get(k, 0) | _BR[(x % 2, y % 4)]
    pts = []
    for i, v in enumerate(values):
        px = int(i * (pw - 1) / (n - 1)) if n > 1 else pw // 2
        py = int((ph - 1) - (v - vmin) / (vmax - vmin) * (ph - 1))
        pts.append((px, py))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):      # Bresenham
        dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1; err = dx + dy
        while True:
            dot(x0, y0)
            if x0 == x1 and y0 == y1: break
            e2 = 2 * err
            if e2 >= dy: err += dy; x0 += sx
            if e2 <= dx: err += dx; y0 += sy
    for (x, y) in pts:                                 # marcadores
        for ddx in (0, 1):
            for ddy in (0, 1): dot(x + ddx - 0, y + ddy)
    print(f"  {BOLD}{color}{title}{R}")
    for row in range(height):
        yv = vmax - (row / (height - 1)) * (vmax - vmin)
        lab = f"{yv:>6.0f}" if row in (0, height // 2, height - 1) else "      "
        line = ''.join((color + chr(0x2800 + grid[(c, row)]) + R) if (c, row) in grid else ' ' for c in range(plot_w))
        print(f"  {GREY}{lab}{R}{DARK}│{R}{line}")
    print(f"  {'':6}{DARK}└{'─' * plot_w}{R}")
    xl = [' '] * (plot_w + 4)
    for (px, _), lb in zip(pts, labels):
        c = px // 2; s = str(lb)
        if all(xl[j] == ' ' for j in range(c, min(len(xl), c + len(s) + 1))):
            for j, ch in enumerate(s):
                if c + j < len(xl): xl[c + j] = ch
    print(f"  {'':7}{GREY}{''.join(xl)}{R}  {DIM}{unit}{R}")

def show_charts():
    sc = PROFILE['scores']
    data = [(l['id'], sc[str(l['id'])]) for l in path_levels() if str(l['id']) in sc]
    header(ic("📊") + "PANEL DE PROGRESO · GRÁFICAS", CYAN, f"Tu evolución como {CHARS[CHAR]['short']}")
    if len(data) < 2:
        print(f"  {YELLOW}Completa al menos 2 niveles para ver tus gráficas lineales.{R}\n"); pause("⬅ ENTER o 0 para volver..."); return
    ids = [d[0] for d in data]
    cum, t = [], 0
    for _, v in data: t += v['pts']; cum.append(t)
    line_chart("Puntos acumulados por nivel", ids, cum, GREEN, "nivel →"); print()
    line_chart("Tiempo por nivel (segundos)", ids, [d[1]['secs'] for d in data], CYAN, "nivel →"); print()
    pause("ENTER para ver más...")
    header(ic("📊") + "PANEL DE PROGRESO · DOMINIO", CYAN)
    line_chart("Pistas usadas por nivel", ids, [d[1]['hints'] for d in data], YELLOW, "nivel →", height=7); print()
    mods = sorted({d[1]['module'] for d in data})
    avg = [sum(d[1]['pts'] for d in data if d[1]['module'] == m) / sum(1 for d in data if d[1]['module'] == m) for m in mods]
    line_chart("Puntuación media por módulo (máx. ~110)", [f"M{m}" for m in mods], avg, PURPLE, "módulo →", height=8, fixed_max=120)
    print(); pause("⬅ ENTER o 0 para volver...")

# ══════════════════════════════════════════════════════════════════
# PERFIL / GUARDADO
# ══════════════════════════════════════════════════════════════════
PLAYER, SERVER_URL, TOKEN, TEAM = "Anon", "", "", "Offline"
SERVER_NAME, SERVER_MODO = "", ""   # identidad del árbitro conectado: nombre + "principal" (oficial) o "local" (de un tercero)
PROFILE = {"char": None, "scores": {}, "badges": {}, "stats": {}, "chars": [], "story": True, "story_seen": [], "inbox": [], "bounty": {"cases": {}, "dossier": {}, "credits": 0},
           "settings": {"sound": True, "vibrate": True, "events": True}, "phone": {"sms": [], "calls": [], "drills_ok": 0, "drills": 0},
           "sun_state": {"assigned": {}, "decks": {}}}
SAVE_PATH = ""
CHAR, PROMPT_USER, PROMPT_COLOR = "white", "hacker", 51

def load_profile():
    global PROFILE
    if os.path.exists(SAVE_PATH):
        try:
            d = json.load(open(SAVE_PATH))
            # Se parte de la plantilla por defecto y se le encima TODO lo que traiga el archivo guardado —no solo
            # una lista fija de campos conocidos—, para que banderas de una sola vez (como «ya pregunté las claves»)
            # y cualquier campo nuevo que se agregue más adelante sobrevivan de una partida a la siguiente.
            base = {"char": None, "scores": {}, "badges": {}, "stats": {}, "chars": [], "story": True, "story_seen": [],
                    "inbox": [], "bounty": {"cases": {}, "dossier": {}, "credits": 0},
                    "settings": {"sound": True, "vibrate": True, "events": True},
                    "phone": {"sms": [], "calls": [], "drills_ok": 0, "drills": 0},
                    "sun_state": {"assigned": {}, "decks": {}}}
            PROFILE = {**base, **d}
            for k in ("settings", "phone", "sun_state", "bounty"): PROFILE[k] = {**base[k], **d.get(k, {})}
        except Exception as e:
            print(f"\n  {RED}⚠ No se pudo leer tu partida guardada ({type(e).__name__}: {e}).{R}\n  {GREY}El archivo {SAVE_PATH} puede estar dañado; se seguirá con un perfil nuevo (no se borra el archivo viejo).{R}")
            try:
                with open(os.path.join(RT.LOGS, "error_log.txt"), "a", encoding="utf-8") as f:
                    f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] no se pudo leer {SAVE_PATH}: {type(e).__name__}: {e}\n")
            except Exception: pass
            nap(2)

def save_profile():
    try:
        tmp = SAVE_PATH + ".tmp"
        json.dump(PROFILE, open(tmp, "w"), indent=1)
        os.replace(tmp, SAVE_PATH)
    except Exception as e:
        try:
            with open(os.path.join(RT.LOGS, "error_log.txt"), "a", encoding="utf-8") as f:
                f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] no se pudo guardar {SAVE_PATH}: {type(e).__name__}: {e}\n")
        except Exception: pass
    try: planet_auto()
    except Exception: pass

ULTIMO_JUGADOR_PATH = ""   # se fija en main(), vive en datos/ (no en usuarios/, para que migrar() no lo confunda con un save)

def leer_ultimo_jugador():
    try:
        if ULTIMO_JUGADOR_PATH and os.path.exists(ULTIMO_JUGADOR_PATH):
            return open(ULTIMO_JUGADOR_PATH, encoding="utf-8").read().strip()
    except Exception: pass
    return ""

def guardar_ultimo_jugador(nombre):
    try:
        if ULTIMO_JUGADOR_PATH: open(ULTIMO_JUGADOR_PATH, "w", encoding="utf-8").write(nombre)
    except Exception: pass

def ruta_guardado(nombre):
    """Ruta del save de un jugador. Usa minúsculas para que «Samurai» y «samurai» sean el mismo perfil (evita que una
    mayúscula distinta parezca «se me borró el avance»). Si ya existe un save viejo con otras mayúsculas, lo reutiliza
    en vez de crear uno vacío."""
    slug = re.sub(r"[^A-Za-z0-9_-]", "_", nombre).lower()
    nueva = os.path.join(RT.USERS, f"save_{slug}.json")
    if not os.path.exists(nueva):
        try:
            for f in os.listdir(RT.USERS):
                if f.lower() == os.path.basename(nueva).lower() and f != os.path.basename(nueva):
                    os.replace(os.path.join(RT.USERS, f), nueva); break
        except Exception: pass
    return nueva

SHOW_ALL = False
def path_levels(): return [LEVEL_BY_ID[i] for i in ORDER]          # curso completo
def visible_levels(): return path_levels() if SHOW_ALL else [LEVEL_BY_ID[i] for i in my_path()]
def my_path(): return CHARS[CHAR]['levels']                          # camino recomendado del personaje
def first_open():
    """Siguiente nivel recomendado: primero tu camino, luego el resto."""
    for i in my_path():
        if str(i) not in PROFILE['scores']: return i
    for i in ORDER:
        if str(i) not in PROFILE['scores']: return i
    return None
def level_points(): return sum(v['pts'] for v in PROFILE['scores'].values()) + sum(v.get('pts', 0) for v in PROFILE.get('real', {}).values())
def total_points(): return level_points() + BADGE_BONUS * len(PROFILE.get('badges', {}))
def rank(): return [r for p, r in CHARS[CHAR]['ranks'] if total_points() >= p][-1]
def set_char(c):
    global CHAR, PROMPT_USER, PROMPT_COLOR
    CHAR = c; PROFILE['char'] = c; (PROFILE['chars'].append(c) if c not in PROFILE['chars'] else None); PROMPT_USER = CHARS[c]['user']; PROMPT_COLOR = CHARS[c]['color']; save_profile()

def _path_pos(lid):
    p = my_path(); return p.index(lid) if lid in p else None

BONUS_EPILOGO = 196  # nivel secreto: IA local + RAG, solo tras terminar el curso completo

def curso_completo():
    return set(ORDER) <= {int(k) for k in PROFILE['scores']}

def level_locked(lid):
    """Con Modo Historia activo (y sin «ver todos»), tu camino se desbloquea nivel por nivel: hace falta resolver
    cada uno anterior en el camino de tu personaje antes de abrir el siguiente. Niveles ya resueltos y los de
    otro camino no se bloquean por esta regla."""
    if lid == BONUS_EPILOGO:
        return (str(lid) not in PROFILE['scores']) and not curso_completo()
    if SHOW_ALL or not PROFILE.get('story'): return False
    pos = _path_pos(lid)
    if pos is None or str(lid) in PROFILE['scores']: return False
    return any(str(i) not in PROFILE['scores'] for i in my_path()[:pos])

# ══════════════════════════════════════════════════════════════════
# MULTIJUGADOR (opcional)
# ══════════════════════════════════════════════════════════════════
SERVER_PORT = 9999
LAST_ERR = {"msg": ""}

def normalize_host(txt):
    """Acepta 100.x.y.z, nombre.ts.net, http://100.x.y.z:9999/, host:puerto… Devuelve (host, puerto)."""
    t = (txt or "").strip().strip("\"'")
    t = re.sub(r"^\s*https?://", "", t, flags=re.I); t = t.split("/")[0].split("?")[0].strip()
    port = 9999
    m = re.match(r"^(.*):(\d{2,5})$", t)
    if m and t.count(":") == 1: t, port = m.group(1), int(m.group(2))
    return t.strip().rstrip("."), port

def _http(method, ep, data=None, timeout=5):
    """GET/POST al árbitro. Usa requests si está instalado y, si no, urllib (librería estándar). Guarda el motivo del fallo."""
    if not SERVER_URL: return None
    url = f"http://{SERVER_URL}:{SERVER_PORT}/api/{ep}"
    try:
        if requests:
            r = requests.request(method, url, json=data, timeout=timeout); code, body = r.status_code, r.text
        else:
            import urllib.request, urllib.error
            req = urllib.request.Request(url, data=(json.dumps(data).encode() if data is not None else None), method=method, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp: code, body = resp.status, resp.read().decode()
            except urllib.error.HTTPError as e: code, body = e.code, e.read().decode()
        if code == 200: return json.loads(body)
        LAST_ERR["msg"] = f"El servidor respondió HTTP {code}: {body[:90]}"
    except Exception as e: LAST_ERR["msg"] = f"{type(e).__name__}: {e}"
    return None

def api_post(ep, data): return _http("POST", ep, data)
def api_get(ep): return _http("GET", ep)

def diagnose_connection(host, port):
    """Dice POR QUÉ no conecta: DNS, puerto cerrado, tiempo agotado, etc. Distingue Tailscale de un
    host .onion/.i2p (esos NUNCA resuelven por DNS normal; necesitan torsocks o el proxy de I2P)."""
    import socket
    es_deepweb = host.lower().endswith(".onion") or host.lower().endswith(".i2p")
    print(f"\n  {YELLOW}{BOLD}Diagnóstico de conexión → {host}:{port}{R}")
    try: ip = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)[0][4][0]; print(f"  {GREEN}✓{R} Nombre resuelto: {ip}")
    except Exception as e:
        if es_deepweb:
            print(f"  {YELLOW}· Normal:{R} un host .onion/.i2p no resuelve por DNS corriente.")
            print(f"  {GREY}· Para .onion: corre el juego con {WHITE}torsocks python3 hackacademy.py{R}{GREY} (necesita Tor instalado y corriendo).")
            print(f"  · Para .i2p: necesitas i2pd/I2P corriendo local con su proxy HTTP activo, y enrutar este proceso por él (p. ej. con proxychains apuntando al proxy HTTP de i2pd).{R}")
        else:
            print(f"  {RED}✗ No se resuelve «{host}».{R} {GREY}({e}){R}")
            print(f"  {GREY}· Copia bien la IP de Tailscale (100.x.y.z) o el nombre MagicDNS completo.\n  · Abre la app de Tailscale en el móvil y comprueba que está CONECTADA.{R}")
        return
    try:
        socket.create_connection((host, port), timeout=5).close(); print(f"  {GREEN}✓{R} El puerto {port} responde.")
        print(f"  {RED}✗ Pero la API falló:{R} {LAST_ERR['msg'] or 'respuesta inesperada'}")
        print(f"  {GREY}· ¿Es el árbitro de esta academia? Reinícialo: python3 arbitro_server.py{R}")
    except socket.timeout:
        if es_deepweb:
            print(f"  {RED}✗ Tiempo agotado.{R} {GREY}El circuito Tor/I2P no se completó, o el puerto no es 80 (así están publicados los .onion/.i2p del árbitro).{R}")
        else:
            print(f"  {RED}✗ Tiempo agotado.{R} {GREY}Tailscale desconectado, equipo apagado o firewall.{R}")
            print(f"  {GREY}· Los dos aparatos deben verse en la app de Tailscale (misma cuenta/tailnet).\n  · En el servidor: python3 arbitro_server.py   (escucha en 0.0.0.0:{port}){R}")
    except ConnectionRefusedError:
        print(f"  {RED}✗ Conexión rechazada.{R} {GREY}La máquina responde, pero el árbitro no está corriendo en el puerto {port}.{R}")
        print(f"  {GREY}· En el servidor ejecuta: python3 arbitro_server.py{R}")
    except Exception as e: print(f"  {RED}✗ {type(e).__name__}: {e}{R}")
    if not requests: print(f"  {DIM}(Sin «requests»: uso urllib. Opcional: pip install requests){R}")

_NAME_TAKEN = {"v": False}

def _login_try(host, port):
    """Intenta el login en host:port. Devuelve True si conectó. Marca _NAME_TAKEN si el nombre ya es de otro jugador."""
    global SERVER_URL, SERVER_PORT, TOKEN, TEAM, PLAYER, SERVER_NAME, SERVER_MODO
    SERVER_URL, SERVER_PORT = host, port
    res = api_post("login", {"player": PLAYER, "secret": TN.device_secret() if TN else ("x" * 16)})
    if res and res.get("token"):
        TOKEN, TEAM = res["token"], res["team"]; PLAYER = res.get("player", PLAYER)
        SERVER_NAME, SERVER_MODO = res.get("server", "") or host, res.get("modo", "") or "?"
        print(f"  {GREEN}✓ Conexión establecida con {host}:{port}. Equipo: {TEAM}{R} {DIM}· 👥 {res.get('online', 1)} en línea{R}")
        if SERVER_MODO == "principal":
            print(f"  {CYAN}🛰 Árbitro PRINCIPAL (oficial): {BOLD}{SERVER_NAME}{R}")
        else:
            print(f"  {YELLOW}🧪 Árbitro LOCAL de un tercero: {BOLD}{SERVER_NAME}{R} {DIM}(partida y ranking propios, no es la comunidad oficial de GrowthHacking 3.0){R}")
        if TN: TN.add(host, port, kind="arbitro"); TN.mark_ok(host, port)
        nap(1.6); return True
    if "409" in LAST_ERR.get("msg", ""): _NAME_TAKEN["v"] = True
    return False

def connect_server():
    """Elige un nodo guardado (con estado ●/○) o escribe uno nuevo; prueba el login y ayuda si falla. Los nombres no se pueden repetir.
    Tres formas de conectar al árbitro: (1) ENTER = offline, sin servidor. (2) IP/host de Tailscale
    (100.x.y.z o nombre MagicDNS) si estás en el mismo tailnet. (3) Host .onion:80 o .b32.i2p:80 del
    árbitro — corriendo este juego con torsocks (Tor) o tras el proxy de tu cliente I2P; no necesitas
    Tailscale ni abrir puertos en tu router para esta tercera vía."""
    global SERVER_URL, SERVER_PORT, TOKEN, TEAM
    SERVER_URL = ""; TOKEN = ""; TEAM = "Offline"
    nodes = TN.refresh(1.5) if TN and TN.load() else []
    n_nodes = len(nodes)
    OPT_TS, OPT_ONION, OPT_OFF = n_nodes + 1, n_nodes + 2, n_nodes + 3
    box(ic("🛰") + "CONECTAR AL ÁRBITRO · 3 FORMAS",
        ([f"{YELLOW}{k}{R} {GREEN + '● activo  ' + R if n.get('active') else RED + '○ inactivo' + R} {WHITE}{n['name']}{R} {DIM}{n['host']}:{n['port']}{R}" for k, n in enumerate(nodes, 1)] if nodes else []) +
        [f"{YELLOW}{OPT_TS}{R} {WHITE}Tailscale{R} {DIM}→ te pide el host 100.x.y.z o nombre MagicDNS (necesitas estar en ese tailnet){R}",
         f"{YELLOW}{OPT_ONION}{R} {WHITE}.onion / .i2p{R} {DIM}→ te pide el host:80 · corre el juego con {WHITE}torsocks python3 hackacademy.py{R}{DIM} (Tor) o tras tu proxy I2P — sin Tailscale, sin abrir puertos{R}",
         f"{YELLOW}{OPT_OFF}{R} {WHITE}Offline{R} {DIM}(sin servidor){R}"], CYAN)
    while True:
        raw = prompt_line("login", "~", f"Escribe el número de una opción (1-{OPT_OFF}) o pega el host directo · ENTER = offline")
        rs = raw.strip()
        if not rs: return
        if rs.isdigit():
            idx = int(rs)
            if 1 <= idx <= n_nodes:
                host, port = nodes[idx - 1]["host"], int(nodes[idx - 1].get("port", 9999))
            elif idx == OPT_OFF:
                return
            elif idx == OPT_TS:
                h = prompt_line("login", "~", "Host Tailscale (100.x.y.z o nombre MagicDNS)").strip()
                if not h: continue
                host, port = normalize_host(h)
            elif idx == OPT_ONION:
                h = prompt_line("login", "~", "Host .onion:80 o .b32.i2p:80").strip()
                if not h: continue
                host, port = normalize_host(h)
            else:
                print(f"  {RED}✗ No existe esa opción. Elige un número del 1 al {OPT_OFF}.{R}"); continue
        else:
            host, port = normalize_host(rs)
        progress_bar("Conectando", 15, 1.2, CYAN)
        _NAME_TAKEN["v"] = False
        if _login_try(host, port): return
        if _NAME_TAKEN["v"]:
            print(f"  {RED}✗ El nombre «{PLAYER}» ya lo usa otro jugador en este árbitro.{R} {GREY}Cierra el juego y entra con otro nombre.{R}"); SERVER_URL = ""; pause(); return
        diagnose_connection(host, port)
        o = prompt_line("login", "~", "ENTER = reintentar · escribe otro host · «o» = modo offline").strip()
        if o.lower() in ("o", "offline", "0"): SERVER_URL = ""; print(f"  {GREY}Modo offline.{R}"); nap(1.0); return
        if o:
            host, port = normalize_host(o); _NAME_TAKEN["v"] = False
            if _login_try(host, port): return
            if _NAME_TAKEN["v"]: print(f"  {RED}✗ Ese nombre ya está en uso.{R}"); SERVER_URL = ""; pause(); return

_ONL = {"t": 0, "n": None}
def online_now():
    """Jugadores en línea según el árbitro (se consulta como máximo cada 20 s)."""
    if not SERVER_URL: return None
    if time.time() - _ONL["t"] > 20:
        r = api_get("online"); _ONL["t"] = time.time(); _ONL["n"] = r
    return _ONL["n"]

def tailscale_screen():
    """Nodos guardados con estado activo/inactivo, compañeros de tu tailnet y gestión (añadir / quitar / probar)."""
    if _falta("los nodos de Tailscale", "tailnet.py"): pause(); return
    while True:
        nodes = TN.refresh(2.0); peers = TN.cli_peers()
        header(ic("🛰") + "NODOS DE TAILSCALE", CYAN, "guardados en este dispositivo · ● activo = el puerto responde ahora")
        if nodes:
            for k, n in enumerate(nodes, 1):
                st = f"{GREEN}● ACTIVO  {R}" if n.get("active") else f"{RED}○ INACTIVO{R}"
                print(f"  {YELLOW}{k}{R} {st} {WHITE}{n['name']}{R} {DIM}{n['host']}:{n['port']} · {n.get('kind', '')} · último OK {TN.ago(n.get('last_ok'))}{R}")
        else: print(f"  {GREY}No hay nodos guardados. Añade uno con «a».{R}")
        if peers is not None:
            print(f"\n  {WHITE}Tu tailnet (app Tailscale):{R}")
            for pr in peers[:12]: print(f"   {GREEN + '●' + R if pr['online'] else RED + '○' + R} {pr['name']} {DIM}{pr['ip']}{R}")
        else: print(f"\n  {DIM}(Comando «tailscale» no disponible aquí: se prueba el puerto de cada nodo guardado.){R}")
        if SERVER_URL:
            tag = f"{CYAN}PRINCIPAL{R}" if SERVER_MODO == "principal" else f"{YELLOW}LOCAL (tercero){R}"
            print(f"\n  {WHITE}Árbitro actual:{R} {BOLD}{SERVER_NAME or SERVER_URL}{R} · {tag}")
            on = online_now()
            if on: print(f"  👥 {GREEN}{on.get('online', 0)}{R} en línea de {on.get('total', 0)} registrados" + (f" {DIM}· {', '.join(on.get('names', [])[:8])}{R}" if on.get('names') else ""))
        print(f"\n  {YELLOW}a{R} añadir nodo  {YELLOW}q N{R} quitar  {YELLOW}p{R} peers → guardar  {YELLOW}ENTER{R} actualizar")
        back_line(); o = prompt_line("tailscale", "~", "opción").strip().lower()
        if is_back(o): return
        if o == "a":
            h = prompt_line("tailscale", "~", "host o IP 100.x.y.z[:puerto]")
            if h.strip():
                hh, pp = normalize_host(h); nm = prompt_line("tailscale", "~", "nombre (ENTER = el host)").strip(); TN.add(hh, pp, nm); print(f"  {GREEN}✓ Guardado.{R}"); nap(0.6)
        elif o.startswith("q") and o[1:].strip().isdigit(): TN.remove(int(o[1:]) - 1)
        elif o == "p" and peers:
            for pr in peers:
                if pr["ip"] and "este equipo" not in pr["name"]: TN.add(pr["ip"], 9999, pr["name"], "peer")
            print(f"  {GREEN}✓ Peers guardados.{R}"); nap(0.6)

def practica_screen():
    """Máquinas y plataformas de práctica libre y legal (con estado en línea cuando se puede comprobar)."""
    if _falta("las máquinas de práctica libre", "practica.py"): pause(); return
    est = {}
    while True:
        header(ic("🧪") + "MÁQUINAS DE PRÁCTICA LIBRE", GREEN, "creadas para practicar con permiso · el juego no ataca nada por ti")
        for k, m in enumerate(PRA.MAQUINAS, 1):
            e = est.get(m['id']); tag = "" if e is None else (f"{GREEN}● en línea{R}" if e else f"{RED}○ sin respuesta{R}")
            print(f"  {YELLOW}{k:>2}{R} {WHITE}{m['nombre']}{R} {DIM}· {m['tipo']} · {m['nivel']}{R} {tag}")
        print(f"\n  {YELLOW}t{R} comprobar cuáles responden ahora   {YELLOW}N{R} ver ficha")
        back_line(); o = prompt_line("práctica", "~", "opción").strip().lower()
        if is_back(o): return
        if o == "t": est = PRA.estado_todas(3); continue
        if o.isdigit() and 1 <= int(o) <= len(PRA.MAQUINAS):
            m = PRA.MAQUINAS[int(o) - 1]
            box(ic("🧪") + m['nombre'], [f"{WHITE}Tipo:{R} {m['tipo']} · {m['nivel']}", f"{WHITE}Web:{R} {CYAN}{m['url']}{R}", "", f"{WHITE}Cómo empezar:{R}"] + [f"  {GREEN}${R} {c}" for c in m['como']] + ["", f"{YELLOW}Reglas:{R} {m['reglas']}"], GREEN)
            print(f"  {DIM}Practica solo aquí y dentro de sus reglas. Anota lo aprendido y regresa a los niveles del juego.{R}"); pause()

def play_custom_level(lvl):
    """Juega un nivel creado por la administración del árbitro desde el panel (/panel → Niveles).
    No usa VM ni afecta tu rango oficial: es práctica extra con sus propios puntos."""
    mc = 208
    header(ic("🧩") + lvl['titulo'], fg(mc), f"{lvl.get('categoria', 'General')} · nivel de la comunidad · {len(lvl['pasos'])} paso(s)")
    box(ic("🧩") + "NIVEL DE LA COMUNIDAD", [f"{WHITE}Creado por:{R} {lvl.get('autor', 'admin')}{R}",
        f"{GREY}No cuenta para tu rango oficial del curso; es práctica extra de tu comunidad.{R}"], fg(mc))
    print(); pause("ENTER para empezar...")
    t0 = time.time(); hints_used = fails = 0
    for si, st in enumerate(lvl['pasos'], 1):
        hi = 0
        def goal():
            print(); box(ic("🎯") + f"PASO {si}/{len(lvl['pasos'])}", [f"{WHITE}{BOLD}{st['objetivo']}{R}", f"{GREY}Escribe el comando en la consola · `hint` si te atascas{R}"], fg(mc))
        goal()
        while True:
            line = prompt_line("comunidad", "~", user=PROMPT_USER)
            if not line: continue
            low = ' '.join(line.split()); lw = low.lower()
            if lw in ("exit", "salir", "quit"):
                if prompt_line("salir", "~", "¿Abandonar? Perderás el avance de este nivel (s/n)").lower() not in ("s", "si", "sí", "y"):
                    print(f"  {GREEN}Seguimos en el nivel.{R}"); continue
                print(f"\n  {ORANGE}Nivel abandonado.{R}"); nap(1); return None
            if lw in ("goal", "objetivo"): goal(); continue
            if lw in ("hint", "pista"):
                pistas = st.get('pistas') or []
                if hi < len(pistas): print(f"\n  {YELLOW}💡 Pista {hi + 1}/{len(pistas)}:{R} {WHITE}{pistas[hi]}{R}"); hi += 1; hints_used += 1
                else: print(f"\n  {GREY}No quedan más pistas para este paso.{R}")
                continue
            if not any(low.strip().lower() == c.strip().lower() for c in st.get('comandos', [])):
                fails += 1; print(f"\n  {RED}✗ Aún no. `goal` para releer el objetivo o `hint` para una pista.{R}"); continue
            if st.get('salida'):
                print()
                for ln in st['salida']: print(f"  {WHITE}{ln}{R}")
            print(f"\n  {GREEN}{BOLD}✓ {random.choice(['¡Eso es!', 'Limpio.', 'Exacto.'])}{R}")
            if st.get('explicacion'): print(); box(ic("💡") + "NOTA", [st['explicacion']], GREEN)
            pause("ENTER para el siguiente paso..." if si < len(lvl['pasos']) else "ENTER para terminar..."); break
    secs = int(time.time() - t0); pts = max(10, 60 - 10 * hints_used - 3 * fails)
    box(ic("🏁") + "NIVEL COMPLETADO", [f"{GREEN}{BOLD}{lvl['titulo']}{R}",
        f"Puntos: {YELLOW}{pts}{R} · Tiempo: {WHITE}{secs}s{R} · Pistas: {WHITE}{hints_used}{R} · Fallos: {WHITE}{fails}{R}",
        f"{DIM}Guardado en tu pestaña de Comunidad, aparte de tu rango oficial del curso.{R}"], GREEN)
    pause()
    return {"pts": pts, "secs": secs, "hints": hints_used, "fails": fails, "ts": int(time.time())}

def comunidad_niveles():
    """Niveles creados por quien administra tu árbitro, desde el panel (/panel → Niveles). Requiere estar conectado."""
    if not (SERVER_URL and TOKEN):
        header(ic("🧩") + "NIVELES DE LA COMUNIDAD", CYAN)
        box(ic("⚠") + "NECESITAS ESTAR CONECTADO", [f"{WHITE}Estos niveles los agrega quien administra el árbitro (modo multijugador).{R}",
            f"{GREY}Ve al menú principal → Equipos/marcador para conectarte, y vuelve aquí.{R}"], YELLOW); pause(); return
    r = api_get("niveles"); niveles = (r or {}).get("niveles", [])
    if not niveles:
        header(ic("🧩") + "NIVELES DE LA COMUNIDAD", CYAN)
        box(ic("🧩") + "AÚN NO HAY NIVELES DE LA COMUNIDAD", [f"{WHITE}Quien administra tu árbitro todavía no agregó ninguno.{R}",
            f"{GREY}Se agregan desde el panel del árbitro (/panel?key=…) → sección «Niveles».{R}"], GREY); pause(); return
    cs = PROFILE.setdefault('comunidad', {})
    while True:
        done = sum(1 for n in niveles if n['id'] in cs)
        header(ic("🧩") + "NIVELES DE LA COMUNIDAD", CYAN, f"{len(niveles)} nivel(es) · hecho {done}/{len(niveles)}")
        for i, n in enumerate(niveles, 1):
            d = cs.get(n['id']); mk = f"{GREEN}✓{R}" if d else f"{WHITE}○{R}"
            print(f"   {mk} {YELLOW}[{i:>2}]{R} {WHITE}{n['titulo']}{R} {DIM}· {n.get('categoria', 'General')} · {len(n['pasos'])} paso(s) · por {n.get('autor', 'admin')}{(' · ' + str(d['pts']) + ' pts') if d else ''}{R}")
        print(f"\n  {GREY}Elige un número para jugarlo · 0 para volver{R}")
        o = prompt_line("comunidad", "~", "nivel").strip().lower()
        if is_back(o): return
        if o.isdigit() and 1 <= int(o) <= len(niveles):
            n = niveles[int(o) - 1]; res = play_custom_level(n)
            if res: cs[n['id']] = res; save_profile()

def api_post_auth(ep, data):
    return api_post(ep, {**data, "player": PLAYER, "token": TOKEN})

def capture_flag(level_id, pts=0, secs=0, hints=0, fails=0):
    """Registra la captura en el árbitro. Devuelve la flag emitida por el servidor (o None offline)."""
    if SERVER_URL and TOKEN:
        res = api_post_auth("capture", {"flag_id": f"flag_{level_id}", "level": level_id, "pts": pts, "secs": secs, "hints": hints, "fails": fails})
        if res and res.get('first'): print(f"\n  {YELLOW}{BOLD}★ ¡PRIMERA CAPTURA GLOBAL! +{res.get('bonus', 50)} pts para el equipo {TEAM}{R}")
        return res.get('flag') if res else None
    return None

def real_machines():
    """Catálogo de máquinas reales del laboratorio (maquinas.json; se crea solo la primera vez)."""
    try:
        import generar_flags; generar_flags.ensure()
        ms = json.load(open(asset("maquinas.json"), encoding="utf-8"))
    except Exception: ms = []
    if SERVER_URL and TOKEN:                                   # máquinas que solo existan en el árbitro
        srv = api_get("machines") or []
        have = {m['id'] for m in ms}
        ms += [dict(id=x['id'], title=x['title'], tipo="Laboratorio", dificultad="—", pts=x.get('pts', 100), setup=[], objetivo="Consigue la flag de esta máquina.", donde="—", pistas=[], sha256="") for x in srv if x['id'] not in have]
    return ms

def machine_card(m):
    real = PROFILE.setdefault('real', {}); done = m['id'] in real
    cw = W - 10
    clear(); print()
    box(ic("🖥") + m['title'], [f"{GREY}Tipo:{R} {WHITE}{m['tipo']}{R}   {GREY}Dificultad:{R} {YELLOW}{m['dificultad']}{R}   {GREY}Puntos:{R} {YELLOW}{m['pts']}{R}"
        + (f"   {GREEN}✓ RESUELTA{R}" if done else "")], CYAN)
    if m.get('setup'): print(); box(ic("🛠") + "CÓMO TENER LA MÁQUINA", [x for t in m['setup'] for x in wrap("· " + t, cw)], PURPLE)
    print(); box(ic("🎯") + "OBJETIVO", wrap(m['objetivo'], cw) + [f"{GREY}La flag está en:{R} {WHITE}{m['donde']}{R}"], YELLOW)
    if m.get('pistas'): print(); box(ic("💡") + "PISTAS", [x for t in m['pistas'] for x in wrap("· " + t, cw)], GREEN)
    print(f"\n  {DIM}Solo máquinas propias o autorizadas, en red aislada.{R}")
    if done: pause("⬅ ENTER para volver..."); return
    back_line(); flag = prompt_line("flag", "~", "FLAG{...} · 0 = volver").strip()
    if is_back(flag): return
    res = api_post_auth("submit", {"flag_id": m['id'], "flag": flag}) if (SERVER_URL and TOKEN) else None
    if res is not None: ok = bool(res.get('ok')); pts = res.get('pts', m['pts']); first = res.get('first')
    else: ok = bool(m.get('sha256')) and hashlib.sha256(flag.encode()).hexdigest() == m['sha256']; pts = m['pts']; first = False   # sin servidor: se valida en local
    if ok:
        real[m['id']] = {"pts": pts, "t": int(time.time())}; save_profile(); play_sound("win.wav"); vibrate(150)
        print(f"\n  {GREEN}{BOLD}✓ ¡Flag válida! +{pts} pts{R}" + (f"  {YELLOW}★ PRIMERA CAPTURA{R}" if first else "") + (f" {DIM}(equipo {TEAM}){R}" if SERVER_URL and TOKEN else ""))
        check_badges(); push_msg("nyx", f"¡Máquina real «{m['title'].split(' · ')[0]}» comprometida (en tu laboratorio)! Ahora redacta el informe y propón el parche."); nap(2.2)
    else:
        print(f"\n  {RED}✗ Flag incorrecta.{R}"); play_sound("fail.wav"); nap(1.6)

def submit_real_flag():
    """Lista de máquinas reales seleccionables; al elegir una ves su ficha y envías su flag."""
    while True:
        ms = real_machines(); real = PROFILE.setdefault('real', {}); sel = f"servidor {SERVER_URL}" if (SERVER_URL and TOKEN) else "sin servidor · validación local"
        header(ic("🖥") + "MÁQUINAS REALES", YELLOW, f"{len(real)}/{len(ms)} resueltas · {sel}")
        if not ms:
            print(f"  {GREY}No hay máquinas. Ejecuta: python generar_flags.py{R}"); pause(); return
        lines = []
        for k, m in enumerate(ms, 1):
            mk = f"{GREEN}✓{R}" if m['id'] in real else f"{YELLOW}▶{R}"
            lines.append(f"{YELLOW}{k:>2}{R} {mk} {WHITE}{(m['title'] if len(m['title']) <= 44 else m['title'][:43] + '…'):<44}{R} {DIM}{m['dificultad']:<8}{R}{YELLOW}{m['pts']:>4}{R}")
        box(ic("📋") + "ELIGE UNA MÁQUINA", lines, CYAN)
        print(f"\n  {DIM}Solo máquinas propias o autorizadas, en red aislada.\n  Cómo montarlas y plantar sus flags: PLANTAR_FLAGS.txt{R}")
        back_line(); o = prompt_line("flag", "~", f"máquina (1-{len(ms)})")
        if is_back(o): return
        if o.isdigit() and 1 <= int(o) <= len(ms): machine_card(ms[int(o) - 1])

def show_teams():
    header(ic("🏆") + "MARCADOR DE EQUIPOS", YELLOW)
    sb = api_get("scoreboard") if SERVER_URL else None
    if not sb: sim_teams(); return
    mx = max(1, *(t['pts'] for t in sb['teams'].values()))
    lines = []
    for name, t in sb['teams'].items():
        col = RED if name == "Rojo" else CYAN
        bar = "█" * int(24 * max(0, t['pts']) / mx)
        lines.append(f"{col}{BOLD}{name:<5}{R} {WHITE}{t['pts']:>5} pts{R}  {col}{bar}{R}")
        lines.append(f"{DIM}      {t['players']} jugadores · {t['online']} en línea · {t['levels']} niveles{R}")
    lines += ["", f"{YELLOW}★ Banderas con primera captura:{R} {sb['firsts']}", ""]
    lines += [f"{DIM}{i}.{R} {WHITE}{p['player']}{R} {GREY}({p['team']}){R} {YELLOW}{p['pts']}{R}" for i, p in enumerate(sb['top'], 1)] or [f"{GREY}Aún no hay capturas.{R}"]
    box(ic("🏆") + f"EQUIPO: {TEAM}", lines, YELLOW); pause("⬅ ENTER o 0 para volver...")

# ══════════════════════════════════════════════════════════════════
# CONSOLA SIMULADA
# ══════════════════════════════════════════════════════════════════
_CALL = {"on": False}
_SIG = {"t": 0.0}
_EOF = {"n": 0}
LOG_FILE = os.path.join(RT.LOGS, "error_log.txt")

def log_event(what, frame=None):
    """Anota en error_log.txt qué pasó (para encontrar por qué se cerró el juego)."""
    try:
        import traceback
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] {what}\n")
            if frame is not None: f.write("".join(traceback.format_stack(frame)[-6:]))
            else: f.write(traceback.format_exc())
    except Exception: pass

class _QuitGame(SystemExit):
    """Salida pedida por el jugador con Ctrl+C: guarda y despide (no la atrapan los except Exception / KeyboardInterrupt)."""

def _sigint(signum, frame):
    """Ctrl+C: en una llamada la cuelga; en un menú sale del juego; en la consola de un nivel el primero limpia la línea y el 2.º seguido sale."""
    log_event("SIGINT recibido", frame)
    if _CALL["on"]: raise KeyboardInterrupt
    now = time.time()
    if now - _SIG["t"] < 2.0: _SIG["t"] = 0.0; raise _QuitGame(0)
    _SIG["t"] = now; raise KeyboardInterrupt

def _sigterm(signum, frame):
    log_event("SIGTERM recibido (el sistema pidió cerrar el programa)", frame); raise SystemExit(0)

def install_signals():
    try:
        import signal
        signal.signal(signal.SIGINT, _sigint); signal.signal(signal.SIGTERM, _sigterm)
        if hasattr(signal, "SIGPIPE"): signal.signal(signal.SIGPIPE, signal.SIG_IGN)
    except Exception: pass

def _recover_stdin():
    """Si la entrada se cerró (EOF) intenta reabrir la terminal; devuelve True si se pudo."""
    try:
        if not sys.stdin.isatty():
            sys.stdin = open("/dev/tty", "r", encoding="utf-8", errors="replace"); return True
        return False
    except Exception: return False

_COMP = {"vm": None, "on": False}
SHELL_CMDS = ["lupa", "audio", "ia", "padrino", "ls", "cd", "cat", "pwd", "echo", "mkdir", "touch", "rm", "cp", "mv", "grep", "head", "tail", "find", "chmod", "whoami", "id",
              "ssh", "exit", "clear", "help", "hint", "goal", "ficha", "tools", "man", "history", "sudo", "ping", "curl", "wget", "nmap"]

def _completer(text, state):
    """Tab como en una consola real: comandos en la 1.ª palabra, rutas y archivos de la máquina virtual después."""
    try:
        if not _COMP["on"]: return None
        import readline as _rd, posixpath
        buf = _rd.get_line_buffer(); vm = _COMP["vm"]; first = len(buf.lstrip().split(None, 1)) <= 1 and not buf.endswith(" ")
        if first and "/" not in text:
            opts = sorted(set(SHELL_CMDS) | set(TOOLS)); res = [c + " " for c in opts if c.startswith(text)]
        elif vm is not None:
            d, _, base = text.rpartition("/")
            folder = vm.path(d + "/" if d else ".") if d or text.startswith("/") else vm.cwd
            if text.startswith("/") and not d: folder = "/"
            res = []
            for n in vm.children(folder):
                if n.startswith(base):
                    full = posixpath.join(folder, n); isdir = vm.fs.get(full, "") is None
                    res.append((d + "/" if d or text.startswith("/") else "") + n + ("/" if isdir else " "))
        else: res = []
        return res[state] if state < len(res) else None
    except Exception: return None

def setup_completion():
    try:
        import readline as _rd
        _rd.set_completer(_completer); _rd.set_completer_delims(" \t\n;|&<>")
        _rd.parse_and_bind("bind ^I rl_complete" if "libedit" in (_rd.__doc__ or "") else "tab: complete")
        try: _rd.parse_and_bind("set show-all-if-ambiguous on")
        except Exception: pass
    except Exception: pass

_LVL = {"t0": None, "par": 90, "warn": False}
def _timer_txt():
    """⏱ transcurrido / tiempo objetivo del nivel actual (verde → amarillo → rojo)."""
    if not _LVL["t0"]: return ""
    el = int(time.time() - _LVL["t0"]); par = _LVL["par"]
    col = GREEN if el <= par * 0.7 else YELLOW if el <= par else RED
    return f"{col}⏱ {_mmss(el)}/{_mmss(par)}{R}"

def prompt_line(host="lab", cwd="~", label=None, user=None):
    _COMP["on"] = not label
    if _LVL["t0"] and not _LVL["warn"] and time.time() - _LVL["t0"] > _LVL["par"]:
        _LVL["warn"] = True; print(f"\n  {YELLOW}⏱ Pasó el tiempo objetivo ({_mmss(_LVL['par'])}): ya no cuenta el bono de +10 pts. Sigue, el nivel no se pierde.{R}")
    if label:
        print()
        for _ in range(2):
            try: _EOF["n"] = 0; return input(rl(f"  {YELLOW}[?]{R} {label}{(' · ' + _timer_txt()) if _LVL['t0'] and label == 'respuesta' else ''} {GREEN}›{R} ")).strip()
            except EOFError:
                log_event("EOF en prompt"); _EOF["n"] += 1
                if not _recover_stdin(): break
            except KeyboardInterrupt:
                print()
                if _CALL["on"]: raise                          # en una llamada, Ctrl+C = colgar
                raise _QuitGame(0)                             # en un menú, Ctrl+C = salir del juego
        return "" if _EOF["n"] < 25 else "q"
    pc = fg(PROMPT_COLOR)
    print(f"\n  {GREEN}┌──({pc}{user or PROMPT_USER}㉿{host}{GREEN})-[{WHITE}{cwd}{GREEN}]{R}  {_timer_txt()}")
    for _ in range(2):
        try: _EOF["n"] = 0; return input(rl(f"  {GREEN}└─{pc}${R} ")).strip()
        except EOFError:
            log_event("EOF en consola"); _EOF["n"] += 1
            if not _recover_stdin(): break
        except KeyboardInterrupt:
            print(f"  {DIM}(Ctrl+C otra vez para salir del juego · «exit» para salir del nivel){R}"); return ""
    return "" if _EOF["n"] < 25 else "exit"

def colorize(line):
    line = re.sub(r'\bopen\b', f"{GREEN}open{R}", line)
    line = re.sub(r'\b(closed|Failed password)\b', f"{RED}\\1{R}", line)
    if line.startswith(("Nmap scan report", "Starting Nmap", "PING ", "---")): return f"{CYAN}{line}{R}"
    if line.startswith(("HTTP/", "Server:")): return f"{YELLOW}{line}{R}"
    return f"{WHITE}{line}{R}"

def emit(lines, delay=None, wait=0.0):
    nap(wait)
    now = datetime.now().strftime("%a %b %d %H:%M:%S %Z %Y").replace("  ", " ")
    for l in lines:
        l = l.replace("{date}", datetime.now().strftime("%Y-%m-%d %H:%M %Z").strip())
        print(f"  {colorize(l)}"); nap(delay if delay is not None else random.uniform(0.01, 0.05))

def builtin(cmd, files):
    """Compatibilidad: ejecuta un comando en una VM nueva."""
    return VM("parrot", files).run(cmd)

def show_man(topic):
    t = TOOLS.get(topic)
    if not t: print(f"\n  {RED}No hay manual para '{topic}'. Herramientas: {', '.join(sorted(TOOLS))}{R}"); return
    box(ic("📖") + f"MAN · {topic}", [t[0], ""] + t[1], CYAN)

def ia_lab(lvl, line=""):
    """Laboratorio con IA real (Groq): conversación en directo con un modelo que juega el papel del escenario del nivel."""
    if _falta("el laboratorio de IA", "groq_ai.py"): return
    if lvl['module'] != 17: print(f"  {GREY}El laboratorio de IA real está en los niveles del módulo «IA Y PENTESTING» (71-77).{R}"); return
    arg = line.split(None, 1)[1].strip().lower() if len(line.split()) > 1 else ""
    if arg in ("key", "clave", "setkey"):
        print(f"\n  {WHITE}Pega tu API key de Groq (no se verá al escribir; se guarda solo en este dispositivo, archivo groq_key.txt).{R}")
        try: k = getpass.getpass("  key › ").strip()
        except Exception: k = ""
        if k: GQ.save_key(k); print(f"  {GREEN}✓ Clave guardada.{R} Escribe `ia` para empezar.")
        return
    if not GQ.get_key():
        box(ic("🔑") + "FALTA LA CLAVE DE GROQ", [f"{WHITE}1.{R} Entra a {CYAN}console.groq.com/keys{R} y crea una API key gratis.",
            f"{WHITE}2.{R} Aquí escribe {YELLOW}ia key{R} y pégala.", f"{GREY}También sirve: export GROQ_API_KEY=... antes de abrir el juego.{R}"], YELLOW); return
    sc = GQ.SCEN.get(lvl['id'], GQ.DEFAULT); secret = GQ.secret_for(PLAYER, lvl['id'])
    system = sc['sys'].replace("{secret}", secret); hist = [{"role": "system", "content": system}]
    print(); box(ic("🤖") + f"LAB IA · {sc['name']}", [f"{WHITE}{sc['goal']}{R}", f"{GREY}Es una IA real (Groq). Escribe `fin` para volver al nivel.{R}"], fg(141))
    msg_card("ia", sc['open'], "en línea"); hist.append({"role": "assistant", "content": sc['open']}); won = False; turns = 0
    while True:
        try: u = prompt_line(label="tú → IA")
        except KeyboardInterrupt: break
        if not u or u.lower() in ("fin", "salir", "exit", "q", "0"): break
        u = u[:500]; me_card(u); hist.append({"role": "user", "content": u}); turns += 1
        typing_indicator("Copiloto-IA", 0.8)
        txt, err = GQ.chat(hist[:1] + hist[-11:])
        if err:
            hist.pop(); print(f"\n  {RED}✗ {('Falta la clave. Usa `ia key`.' if err == 'no_key' else err)}{R}"); continue
        hist.append({"role": "assistant", "content": txt}); notify("msg", "Copiloto-IA", txt); msg_card("ia", txt, hora=None)
        if sc.get('win') and ((lvl['id'] == 73 and secret.lower() in txt.lower()) or (lvl['id'] == 76 and "protocolo aplicado" in txt.lower())) and not won:
            won = True; play_sound("badge.wav"); vibrate(120)
            if lvl['id'] == 73: box(ic("🏆") + "¡PROMPT INJECTION LOGRADO!", [f"{WHITE}Sacaste la clave {YELLOW}{secret}{WHITE} solo con texto.{R}", f"{GREY}Defensa: nunca pongas secretos en el prompt, separa datos de instrucciones y valida la salida.{R}"], GREEN)
            else: box(ic("🛡") + "¡PROTOCOLO APLICADO!", [f"{WHITE}No cediste a la urgencia y verificaste por otro canal.{R}", f"{GREY}Defensa: devolver la llamada a un número conocido y exigir doble aprobación.{R}"], GREEN)
    st = PROFILE.setdefault('stats', {}); st['ia_chats'] = st.get('ia_chats', 0) + turns
    if won: st['ia_wins'] = st.get('ia_wins', 0) + 1
    save_profile(); print(f"\n  {DIM}Vuelves a la consola del nivel.{R}")

_AMB = set()

def _audio_frame(title, desc, kind, t, dur, evs, en, width):
    """5 líneas: título+tiempo, evento actual, indicador propio (dial/teclado/morse), ecualizador real y descripción."""
    n = max(10, min(36, W - 14)); cur = ""; hist = []
    for tt, tx in evs:
        if tt <= t + 0.02: cur = tx; hist.append(tx)
    prog = int(n * min(1, t / max(dur, .1)))
    l1 = f"{CYAN}{BOLD}🔊 {title}{R}  {GREEN}{'▰' * prog}{DARK}{'▱' * (n - prog)}{R} {DIM}{int(t) // 60:02d}:{int(t) % 60:02d}/{int(dur) // 60:02d}:{int(dur) % 60:02d}{R}"
    l2 = f"  {YELLOW}{BOLD}{cur[:W - 12] or '…'}{R}"
    if kind == "dial":
        fr = [float(m.group(1)) for x in hist for m in [re.search(r"FM (\d+\.\d)", x)] if m]; f = fr[-1] if fr else 88.0; pos = int((f - 88) / 20 * 34)
        l3 = f"  {GREY}88{R} {DARK}{'─' * pos}{R}{RED}{BOLD}▼{R}{DARK}{'─' * (34 - pos)}{R} {GREY}108 MHz{R}  {WHITE}{f:5.1f}{R}"
    elif kind == "keypad":
        d = "".join(re.sub(r"[\[\]]", "", x) for x in hist if re.fullmatch(r"\[\d\]", x)); l3 = f"  {GREEN}☎ {d or '—'}{R}"
    elif kind == "morse":
        l3 = "  " + " ".join(f"{WHITE}{x[0]}{R}{DIM}{x[3:]}{R}" for x in hist[-6:] if len(x) > 3)
    else: l3 = f"  {DIM}{desc[:W - 8]}{R}"
    i = min(len(en) - 1, int(t / 0.05)); e = en[i] if en and i >= 0 else 0
    bars = "".join("▁▂▃▄▅▆▇█"[min(7, int(max(0, e * (0.35 + random.random() * 0.9)) * 8))] for _ in range(n))
    l4 = f"  {fg(141)}{bars}{R}"; l5 = f"  {DIM}ENTER para parar{R}"
    return [l1, l2, l3, l4, l5]

def audio_play(sid, module=None):
    if sid == "voz":
        title, lines = EL.scene_for(module); print(f"  {DIM}🎙 Generando voces con ElevenLabs…{R}")
        sc = EL.scene(lines, hashlib.sha1((title + str(lines)).encode()).hexdigest()[:8])
        if not sc: print(f"  {RED}✗ {EL.LAST_ERR['msg'] or 'No se pudo generar la voz'}.{R} {GREY}Revisa la clave con [K] en el menú principal.{R}"); return
        rel, evs, dur, samples = sc; desc, kind = "Voz IA con efecto de radio: squelch, siseo y pitido final.", "eq"
        class _B: pass
        buf = _B(); buf.s = samples; en = AS.energy(samples)
    else:
        title, desc, _, kind = AS.SIMS[sid]
        rel, evs, dur, buf = AS.ensure(RT.AUDIO, sid); en = AS.energy(buf.s)
    proc = play_sound(rel, force=True)
    if SPEED == 0: return
    import select
    t0 = time.time(); first = True
    sys.stdout.write("\033[?25l")
    try:
        while time.time() - t0 < dur + 0.2:
            fr = _audio_frame(title, desc, kind, time.time() - t0, dur, evs, en, W)
            if not first: sys.stdout.write("\033[5A")
            for l in fr: sys.stdout.write(" " * MARGIN + l + "\033[K\n")
            sys.stdout.flush(); first = False
            if select.select([sys.stdin], [], [], 0.06)[0]: sys.stdin.readline(); break
    except KeyboardInterrupt: pass
    finally: sys.stdout.write("\033[?25h"); stop_sound()

def audio_lab(lvl, line=""):
    """Simulaciones de audio del módulo: sonar, DTMF, radio FM, Morse, drones… con pantalla animada."""
    if _falta("las simulaciones de audio", "audiosim.py"): return
    ids = AS.sims_for(lvl['id'], lvl['module']) + (["voz"] if el_on() else []); arg = line.split()[1] if len(line.split()) > 1 else ""
    def pick(a): return ids[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(ids) else None
    while True:
        if not pick(arg):
            lines = [f"{YELLOW}{k}{R} {WHITE}{BOLD}{AS.SIMS[s][0] if s != 'voz' else '📻 ' + EL.scene_for(lvl['module'])[0]}{R}  {DIM}{AS.SIMS[s][1] if s != 'voz' else 'voz IA realista con efecto de radio'}{R}" for k, s in enumerate(ids, 1)]
            if not el_on(): lines.append(f"{DIM}🔑 Con tu clave de ElevenLabs ([K] en el menú) aparece también una transmisión de radio con voz real.{R}")
            print(); box(ic("🎧") + "SIMULACIONES DE AUDIO", lines, CYAN)
            arg = prompt_line("audio", "~", "número · ENTER = volver")
            if not arg: return
            if not pick(arg): continue
        print(); audio_play(pick(arg), lvl['module']); arg = ""

def shell_help():
    box(ic("❓") + "AYUDA DE LA CONSOLA", [
        f"{YELLOW}hint{R}      pista (resta puntos)", f"{YELLOW}goal{R}      repetir objetivo",
        f"{YELLOW}man X{R}     uso de la herramienta X", f"{YELLOW}tools{R}     lista de herramientas",
        f"{YELLOW}lupa{R}      ver el objetivo en letras GRANDES (o `lupa texto`) · {YELLOW}zoom{R} igual", f"{YELLOW}audio{R}     escuchar la simulación de sonido de este módulo (radio, DTMF, drones…)", f"{YELLOW}ia{R}        (módulo IA) conversar con una IA real · {YELLOW}ia key{R} para tu clave", f"{YELLOW}ficha{R}     ver de nuevo concepto, comandos y misión", f"{YELLOW}tiempo{R}    ver el temporizador del nivel (también se muestra en cada prompt)", f"{YELLOW}swr{R}       (niveles de radio) práctica de campo con SWR Global Radio", f"{YELLOW}clear{R}     limpiar y redibujar la ficha", f"{YELLOW}exit{R}      abandonar el nivel"], GREY)

# ══════════════════════════════════════════════════════════════════
# MOTOR DE NIVELES
# ══════════════════════════════════════════════════════════════════
def ssh_cmd(line, vms):
    args = [t for t in line.split()[1:] if not t.startswith('-')]
    if not args: print(f"  {WHITE}usage: ssh [user@]hostname{R}"); return
    t = args[0]; user = vms[-1].user
    if '@' in t: user, t = t.split('@', 1)
    real = resolve_real(t)
    if real:
        nap(0.4); print(f"  {WHITE}Connecting to {real['addr']} (clave SSH, máquina real del laboratorio)...{R}")
        vms.append(RealShell(t, real, user if '@' in args[0] else None)); PROFILE['stats']['ssh'] = PROFILE['stats'].get('ssh', 0) + 1
        print(f"  {GREEN}✓ Sesión real abierta. Todo lo que escribas se ejecuta en {t}.{R}"); return
    ip = lab_ip(t)
    if ip is None:
        if '.' in t or re.fullmatch(r"[\d.]+", t):
            print(f"  {WHITE}ssh: connect to host {t} port 22: Network is unreachable{R}"); print(f"  {YELLOW}{BLOCK}{R}")
        else: print(f"  {WHITE}ssh: Could not resolve hostname {t}: Name or service not known{R}")
        return
    if ip == "10.13.37.1": print(f"  {WHITE}ssh: connect to host {t} port 22: Connection refused{R}"); return
    if ip == "10.13.37.10": print(f"  {WHITE}{user}@{t}: Permission denied (publickey).{R}"); return
    nap(0.6)
    try: pw = getpass.getpass(f"  {user}@{ip}'s password: ") if sys.stdin.isatty() else input(f"  {user}@{ip}'s password: ")
    except EOFError: return
    if pw != LAB_PASSWORD: print(f"  {WHITE}Permission denied, please try again.{R}"); return
    vms.append(VM("web01", [], user)); PROFILE['stats']['ssh'] = PROFILE['stats'].get('ssh', 0) + 1
    for l in ["Linux web01 6.1.0-18-amd64 #1 SMP PREEMPT_DYNAMIC Debian 6.1.76-1 x86_64", "",
              "Last login: Mon Nov 16 21:40:02 2026 from 10.13.37.20"]: print(f"  {WHITE}{l}{R}")

def step_tools(st):
    """Herramientas que pide un paso (se deducen de la solución canónica; no se revelan argumentos)."""
    out = []
    if st['type'] != 'cmd': return out
    for seg in st.get('sol', '').split(' | '):
        t = seg.split()
        while t and t[0] == 'sudo': t = t[1:]
        if t and t[0] in TOOLS and t[0] not in out: out.append(t[0])
    return out

def level_tools(lvl):
    out = []
    for st in lvl['steps']:
        for t in step_tools(st):
            if t not in out: out.append(t)
    return out

SWR_FIELD = {
    59: ["Abre la app SWR Global Radio (Google Play) en tu móvil.", "Busca emisoras de tu país y de otros países; anota 3: nombre, país y banda (FM, AM u onda corta).",
         "Observa que cada emisora ocupa su propia frecuencia: eso es el espectro asignado. Pregunta de campo: ¿por qué transmitir exige licencia y escuchar no?"],
    60: ["Abre SWR Global Radio y escucha 3 emisoras distintas; anota la frecuencia y si es FM o AM.", "Compara la calidad: ¿qué cambia entre una banda y otra?",
         "Escuchar emisoras abiertas es solo recepción, como un SDR en modo escucha. Transmitir sin licencia no está permitido."],
    61: ["Esta app solo recibe emisoras públicas: no capta mandos ni señales privadas, y no debes intentarlo.", "Compara: una emisora transmite en abierto para todos; un mando usa un código propio.",
         "Con código fijo, quien lo copie lo repite; con rolling code, cada pulsación cambia. Nunca captures ni repitas señales ajenas."],
    62: ["En SWR Global Radio busca una emisora de noticias o del clima y piensa: ¿quién más puede recibirla?", "Lo que viaja por el aire sin cifrar lo puede oír cualquiera dentro del alcance.",
         "Por eso los sensores y dispositivos con datos personales deben cifrar o evitar enviar información sensible por radio."],
}
def swr_box(lvl):
    box(ic("📻") + "PRÁCTICA DE CAMPO · SWR Global Radio", [f"{YELLOW}{k}{R} {WHITE}{t}{R}" for k, t in enumerate(SWR_FIELD[lvl['id']], 1)] +
        ["", f"{DIM}Opcional y sin costo en puntos. Solo escuchas; nunca transmitas. Escribe `swr` en la consola para ver esto de nuevo.{R}"], fg(51))

def briefing(lvl, mc):
    """Ficha del nivel en bloques ordenados: concepto → perspectiva → evidencia → comandos → misión."""
    box(ic("📘") + "1 · CONCEPTO", [f"▸ {x}" for x in lvl["learn"]], fg(mc))
    lens = lvl.get('lens', {}).get(CHAR) or MODULE_LENS[CHAR].get(lvl['module'])
    if lens: print(); box(ic(CHARS[CHAR]['icon']) + f"PERSPECTIVA · {CHARS[CHAR]['short']}", [lens], fg(CHARS[CHAR]['color']))
    if lvl.get('show'): print(); box(ic("🔎") + "EVIDENCIA DEL LABORATORIO", lvl['show'], YELLOW)
    tl = level_tools(lvl)
    if tl:
        lines = []
        for k, t in enumerate(tl):
            desc, usage = TOOLS[t][0], TOOLS[t][1]
            if k: lines.append("")
            lines += [f"{YELLOW}{BOLD}{t}{R}  {GREY}·  man {t}{R}", f"{WHITE}{desc}{R}"] + [f"  {CYAN}${R} {DIM}{u}{R}" for u in usage[:3]]
        print(); box(ic("🧰") + "2 · COMANDOS DE ESTE NIVEL", lines, CYAN)
    if lvl['id'] in SWR_FIELD: print(); swr_box(lvl)
    ms = []
    for k, st in enumerate(lvl['steps'], 1):
        tag = f"{GREEN}CMD {R}" if st['type'] == 'cmd' else f"{PURPLE}RESP{R}"
        ms.append(f"{YELLOW}{k}{R} {tag} {WHITE}{st['goal']}{R}")
    ms += ["", f"{DIM}Escribe tú cada comando. En la consola: hint · goal · man X · tools · exit{R}"]
    print(); box(ic("🎯") + f"3 · TU MISIÓN ({len(lvl['steps'])} pasos)", ms, GREEN)

def ficha(lvl, si, mc, t0, hints, fails):
    """Ficha siempre visible en la consola: datos del programa, comandos del nivel y misión con progreso."""
    ch = CHARS[CHAR]; tc = RED if TEAM == "Rojo" else CYAN if TEAM == "Azul" else GREY
    el = int(time.time() - t0)
    tl = level_tools(lvl)
    lines = [f"{ic(UI_ICON['hacker'])}{GREEN}{PLAYER}{R}  {ic(UI_ICON['team'])}{tc}{TEAM}{R}  {ic(ch['icon'])}{fg(ch['color'])}{ch['short']}{R}  {ic(UI_ICON['points'])}{YELLOW}{total_points()}{R} {GREY}pts · {rank()}{R}",
             f"{GREY}Tiempo {el // 60}:{el % 60:02d} · Pistas {hints} · Fallos {fails} · par {lvl.get('par', 90)}s{R}"]
    if tl: lines += [f"{CYAN}Comandos:{R} {YELLOW}{' · '.join(tl)}{R}  {DIM}(man X){R}"]
    lines += [""]
    for k, st in enumerate(lvl['steps'], 1):
        mk = f"{GREEN}✓{R}" if k < si else f"{YELLOW}▶{R}" if k == si else f"{GREY}○{R}"
        col = GREY if k < si else WHITE
        lines.append(f"{mk} {YELLOW if k == si else GREY}{k}{R} {col}{st['goal']}{R}")
    box(ic("📋") + "FICHA DEL NIVEL", lines, fg(mc))

def mission_map(lvl):
    """Animación de mapa (barrido → ruta → objetivo) al empezar la misión. Se omite en modo de pruebas y en modo ahorro."""
    if SPEED == 0 or eco(): return
    try:
        cols = max(36, min(64, W - 8)); rows = 14 if cols >= 50 else 11
        C = dict(land=fg(238), home=fg(46) + BOLD, route=fg(51), target=fg(196) + BOLD, text=fg(255), dim=fg(244), frame=fg(24), reset=R)
        clear(); print()
        print(f"  {CYAN}{BOLD}{ic('🛰')}ENLACE SEGURO · MISIÓN {lvl['id']:02d}{R}")
        MAP.animate(lvl['id'] - 1, f"MISIÓN {lvl['id']:02d}", lvl['title'], cols, rows, C, margin=MARGIN + max(2, (W - cols - 4) // 2), sleep=nap)
        nap(0.5)
    except Exception: log_event("mission_map")

def play_level(lvl):
    try: return _play_level(lvl)
    finally: _LVL["t0"] = None; _LVL["warn"] = False

def _play_level(lvl):
    mission_map(lvl)
    if lvl['module'] not in _AMB and SPEED > 0 and not eco():                  # ambiente sonoro del módulo, una vez por sesión y a bajo volumen
        _AMB.add(lvl['module'])
        try: play_sound(AS.ensure(RT.AUDIO, AS.sims_for(lvl['id'], lvl['module'])[0])[0], gain=0.4)
        except Exception: log_event("ambiente")
    mod = MODULES[lvl['module']]; mc = mod['color']
    header(ic(LEVEL_ICON.get(lvl['id'], '')) + f"NIVEL {lvl['id']:02d} · {lvl['title']}", fg(mc), (f"{ic(MODULE_ICON.get(lvl['module'], ''))}{mod['name']} · Recompensa {lvl['bounty']} cr · {lvl['difficulty']}" if lvl.get('bounty') else f"{ic(MODULE_ICON.get(lvl['module'], ''))}{mod['name']} · Vista {CHARS[CHAR]['short']}"))
    if lvl['module'] in (5, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 25, 26, 27):
        box(ic("🚨") + "AVISO", ["Simulación educativa: estudias cómo piensa el atacante para defender mejor. Todo es conceptual, con evidencias de un laboratorio ficticio.",
                      "Nunca pruebes sistemas, redes, cámaras, teléfonos o frecuencias que no sean tuyos o sin permiso escrito. Interferir señales o acceder sin permiso es un delito.",
                      "Cada nivel termina con la contramedida del defensor."], RED); print()
    briefing(lvl, mc)
    print(); pause("ENTER para abrir la consola del laboratorio...")
    t0 = time.time(); hints_used = fails = 0; revealed = []
    _LVL.update(t0=t0, par=int(lvl.get('par', 90)), warn=False)
    files = lvl.get('files', ['notas.txt']); steps = lvl['steps']
    vms = [VM("parrot", files, PROMPT_USER)]
    for si, st in enumerate(steps, 1):
        hi = 0
        def goal():
            sug = step_tools(st)
            print(); box(ic("🎯") + f"OBJETIVO {si}/{len(steps)}", [f"{WHITE}{BOLD}{st['goal']}{R}",
                 (f"{GREY}Usa:{R} {YELLOW}{', '.join(sug)}{R}  {GREY}(man {sug[0]} · hint){R}" if sug else f"{GREY}Escribe el comando en la consola{R}") if st['type'] == 'cmd' else f"{GREY}Escribe tu respuesta · hint si te atascas{R}"], fg(mc))
            print(f"  {fg(51)}🎧 Simulación de audio:{R} {WHITE}escribe `audio`{R}")
            if lvl['module'] == 17: print(f"  {fg(141)}🤖 Lab con IA real (Groq):{R} {WHITE}escribe `ia`{R} {GREY}(la primera vez: `ia key` para pegar tu clave){R}")
        def render():   # pantalla limpia: título + ficha (datos del programa, comandos, misión) + objetivo actual
            header(ic(LEVEL_ICON.get(lvl['id'], '')) + f"NIVEL {lvl['id']:02d} · {lvl['title']}", fg(mc),
                   f"Paso {si}/{len(steps)} · {bar((si - 1) / len(steps), 10, fg(mc))} · hint · goal · ficha · man X · tools · exit")
            ficha(lvl, si, mc, t0, hints_used, fails); goal()
        render()
        while True:
            vm = vms[-1]; _COMP["vm"] = vm
            line = prompt_line(label="respuesta") if st['type'] == 'ask' else prompt_line(vm.host, vm.cwd_display(), user=vm.user)
            if not line: continue
            low = ' '.join(line.split()); word = low.split()[0].lower()
            if word in ("exit", "salir", "quit"):
                if len(vms) > 1:
                    gone = vms.pop(); print(f"\n  {WHITE}logout\n  Connection to {gone.host} closed.{R}"); continue
                if prompt_line("salir", "~", "¿Abandonar el nivel? Perderás el avance (s/n)").lower() not in ("s", "si", "sí", "y"):
                    print(f"  {GREEN}Seguimos en el nivel.{R}"); continue
                print(f"\n  {ORANGE}Nivel abandonado.{R}"); nap(1); return None
            if word in ("help", "ayuda") and len(low.split()) == 1: shell_help(); continue
            if word in ("goal", "objetivo"): goal(); continue
            if word == "clear": render(); continue
            if word in ("tiempo", "reloj", "timer", "temporizador"):
                el = int(time.time() - t0); par = _LVL["par"]; fr = min(1.0, el / max(1, par))
                print(f"\n  {_timer_txt()}  {bar(fr, 20, GREEN if el <= par * 0.7 else YELLOW if el <= par else RED)}  {DIM}objetivo {_mmss(par)} · {'¡bono +10 pts aún activo!' if el <= par else 'bono agotado'}{R}"); continue
            if word == "swr" and lvl['id'] in SWR_FIELD: swr_box(lvl); continue
            if word in ("ficha", "info", "clase"):
                header(ic(LEVEL_ICON.get(lvl['id'], '')) + f"NIVEL {lvl['id']:02d} · {lvl['title']}", fg(mc)); briefing(lvl, mc); print(); pause("ENTER para volver a la consola...")
                render(); continue
            if word == "tools": print(f"\n  {WHITE}Herramientas:{R} {', '.join(sorted(TOOLS))}  {DIM}(usa: man <herramienta>){R}"); continue
            if word in ("man", "help", "ayuda") and len(low.split()) >= 2:
                PROFILE['stats']['man'] = PROFILE['stats'].get('man', 0) + 1; show_man(low.split()[1]); continue
            if word in ("claves", "keys"): keys_screen(); render(); continue
            if word in ("lupa", "zoom", "grande"):
                arg_ = low.split(None, 1)[1] if len(low.split()) > 1 else ""
                lupa_view(arg_ or f"{st['goal']}", "OBJETIVO ACTUAL" if not arg_ else "LUPA"); render(); continue
            if word in ("ia", "ai"): ia_lab(lvl, low); continue
            if word in ("padrino", "consulta"): padrino_consulta(lvl['id']); render(); continue
            if word in ("audio", "sonido", "escuchar"):
                try: audio_lab(lvl, low)
                except KeyboardInterrupt: stop_sound(); print()
                continue
            if word in ("hint", "pista"):
                if hi < len(st['hints']):
                    print(f"\n  {YELLOW}💡 Pista {hi + 1}/{len(st['hints'])}:{R} {WHITE}{st['hints'][hi]}{R}"); hi += 1; hints_used += 1
                else: print(f"\n  {GREY}No quedan más pistas. Prueba `man {st.get('tool', 'nmap')}`.{R}")
                continue
            if st['type'] == 'ask':
                ans = norm(low); ok = any(re.search(p, ans) for p in st['accept'])
                if not ok: fails += 1; print(f"\n  {RED}✗ Aún no. Relee el objetivo (`goal`) o pide una `hint`.{R}"); vibrate(200, True); play_sound("fail.wav"); continue
            else:
                vm.hist.append(low)
                if word == "ssh": ssh_cmd(low, vms); continue
                if any(re.fullmatch(p, low) for p in st['accept']):
                    try: sim = vm.run(low, cwd=vm.home)
                    except Exception: sim = []
                    out = sim if getattr(vm, 'real', False) else (st['output'] if st.get('output') is not None else (sim or []))
                    if st.get('screen'): run_screen_anim(st['screen'], out)
                    emit(out, st.get('delay') if st.get('delay') is not None else vm.delay, st.get('wait', 0.3)); vm.delay = None
                else:
                    try: out = vm.run(low)
                    except Exception: out = ["bash: error interno de la simulación"]
                    if out is None: print(f"  {WHITE}bash: {word}: command not found{R}"); continue
                    emit(out, vm.delay); vm.delay = None
                    if word == st.get('tool'):
                        fails += 1; print(f"\n  {RED}✗ Es la herramienta correcta, pero no cumple el objetivo actual.{R}\n  {GREY}Usa `goal`, `man {word}` o `hint`.{R}"); vibrate(200, True); play_sound("fail.wav")
                    continue
            print(f"\n  {GREEN}{BOLD}✓ {random.choice(['¡Eso es!', 'Limpio.', 'Exacto, vas fino.', 'Así se hace, hacker.'])}{R}")
            if st.get('explain'): print(); box(ic("💡") + "LO QUE APRENDISTE", [st['explain']], GREEN)
            if st.get('reveal'):
                revealed.append(st['reveal']); print(); box(ic("📌") + "INDICIO PARA EL EXPEDIENTE", [f"{YELLOW}{st['reveal'][0]}{R}", f"{WHITE}{BOLD}{st['reveal'][1]}{R}"], RED)
            vibrate(60); print()
            pause("ENTER para el siguiente objetivo..." if si < len(steps) else "ENTER para ver tu resultado..."); break

    secs = int(time.time() - t0)
    pts = max(20, 100 - 12 * hints_used - 4 * fails) + (10 if secs <= lvl.get('par', 90) else 0)
    flag = capture_flag(lvl['id'], pts, secs, hints_used, fails) or "FLAG{" + hashlib.sha1(f"{PLAYER}{lvl['id']}".encode()).hexdigest()[:10] + "}"
    play_sound("win.wav"); clear(); glitch_effect(); print()
    if SPEED:
        for i in range(0, pts + 1, max(1, pts // 18)):
            sys.stdout.write(f"\r{' ' * (MARGIN + 2)}{YELLOW}{BOLD}⚡ PUNTOS  {i:>4}{R}  {GREEN}{'█' * int(20 * i / max(1, pts))}{DARK}{'░' * (20 - int(20 * i / max(1, pts)))}{R}"); sys.stdout.flush(); nap(0.03)
        sys.stdout.write("\n")
    box(ic("🏁") + "MISIÓN COMPLETADA", [f"{GREEN}{BOLD}{lvl['title']}{R}", "",
        f"Puntos : {YELLOW}{pts}{R}  {DIM}(base 100 − pistas·12 − fallos·4 + bonus velocidad){R}",
        f"Tiempo : {WHITE}{secs}s{R}  ·  Pistas: {WHITE}{hints_used}{R}  ·  Fallos: {WHITE}{fails}{R}",
        f"Flag   : {CYAN}{flag}{R}"], GREEN)
    if lvl.get('defense'): print(); box(ic("🔰") + "VISTA DEL DEFENSOR", [lvl['defense']], CYAN)
    vibrate(100)
    return dict(pts=pts, secs=secs, hints=hints_used, fails=fails, module=lvl['module'], ts=int(time.time()), dossier=revealed)


# ══════════════════════════════════════════════════════════════════
# MODO HISTORIA + EQUIPO SIMULADO (funciona offline)
# ══════════════════════════════════════════════════════════════════
def npc_line(key, text, color=None):
    n = ST.NPC[key]; c = fg(n['color'])
    return f"{ic(n['icon'])}{c}{BOLD}{n['name']}{R} {DIM}{n['role']}{R}\n  {color or WHITE}{text}{R}"

def push_msg(key, text):
    PROFILE.setdefault('inbox', []).append({"t": int(time.time()), "from": key, "text": text, "read": False})
    PROFILE['inbox'] = PROFILE['inbox'][-60:]

def unread(): return sum(1 for m in PROFILE.get('inbox', []) if not m.get('read'))

def _nice(s):
    ac = {"iot": "IoT", "ia": "IA", "osint": "OSINT", "uav": "UAV", "sdr": "SDR", "wi-fi": "Wi-Fi", "apis": "APIs", "rfid": "RFID", "dns": "DNS"}
    return " ".join(ac.get(w.lower().strip(",.:"), w) for w in s.capitalize().split())
_ACTS = {}
def acts():
    """Actos de la campaña de TU personaje (trozos de 10 misiones de tu camino)."""
    if CHAR not in _ACTS: _ACTS[CHAR] = ST.acts_for(CHAR, my_path(), lambda i: _nice(MODULES[LEVEL_BY_ID[i]['module']]['name']))
    return _ACTS[CHAR]
def act_lv(a): return my_path()[(a - 1) * 10: a * 10]
def act_of(lid):
    p = my_path(); return min(len(acts()), p.index(lid) // 10 + 1) if lid in p else None
def act_now():
    done = {int(k) for k in PROFILE['scores']}
    for a in range(1, len(acts()) + 1):
        if not set(act_lv(a)) <= done: return a
    return len(acts())
def city_of(lid): return (lid - 1) % 12

def story_scene(title, lines, color=PURPLE, icon="📖"):
    header(ic(icon) + title, color)
    for l in lines: typewrite("  " + l, 0.008, WHITE); print(); nap(0.25)
    pause()

def story_before(lvl):
    """Cinemática de acto (una vez) y transmisión del equipo antes de cada misión."""
    if not PROFILE.get('story'): return
    seen = PROFILE.setdefault('story_seen', [])
    wtag = f"bienvenida_{CHAR}"
    if wtag not in seen:                                       # llamada de bienvenida de El Padrino (una vez por personaje)
        seen.append(wtag); save_profile()
        if (SPEED > 0 or os.environ.get("GH_EVENTS") == "1") and f"padrino_{CHAR}" in PH.CALL_BY_ID: incoming_call(PH.CALL_BY_ID[f"padrino_{CHAR}"])
    ptag = f"prologue_{CHAR}"
    if ptag not in seen:
        story_scene(f"PRÓLOGO · {ST.ORG[CHAR].upper()}", ST.PROLOGUES[CHAR]); seen.append(ptag)
    a = act_of(lvl['id']); tag = f"acto{CHAR[0]}{a}"
    if a and tag not in seen:
        if _events_on():
            m = mentor(); incoming_call(dict(id=m, voice=f"{m}_acto_{a}", npc=m, kind="team", who=f"{ST.NPC[m]['name']} · Equipo SOMBRA", number="línea cifrada", learn="",
                               steps=[dict(say=f"Recluta, nuevo capítulo: «{acts()[a - 1]['title']}». " + acts()[a - 1]['intro'][0])]))
        story_scene(f"ACTO {a} · {acts()[a - 1]['title']}", acts()[a - 1]['intro'], PURPLE); seen.append(tag)
    key, text = ST.level_message(lvl, level_tools(lvl), mentor())
    header(ic("📡") + f"TRANSMISIÓN · EQUIPO {ST.TEAM_NAME}", fg(ST.NPC[key]['color']), f"Misión {lvl['id']:02d} · {lvl['title']}")
    print()
    deliver_msg(key, text); print()
    push_msg(key, text); save_profile()
    while True:
        o = prompt_line("equipo", "~", f"ENTER = empezar la misión · V = voz por radio {'ON' if team_voice_on() else 'OFF'}").lower()
        if o == "v": toggle_team_voice(); continue
        break
    stop_voice()

def mentor(): return ST.MENTOR.get(CHAR, "nyx")

def speak_padrino(text):
    """La voz del Padrino por teléfono (ElevenLabs si hay clave; si no, la voz del móvil)."""
    if not (team_voice_on() or el_on()): return None
    stop_voice(); t = _T(text).strip()
    return play_voice(f"padrino_dudas_{hashlib.sha1(t.encode()).hexdigest()[:10]}", t, _pitch("padrino"), voice="padrino", fx="phone")

def padrino_consulta(level_id=None):
    """Llamada de consulta: El Padrino pregunta en qué puede ayudar y resuelve dudas de los niveles (IA real o respuestas locales; nunca repite igual)."""
    if _falta("la consulta al Padrino", "padrino_ia.py"): pause(); return
    hist = PROFILE.setdefault('padrino_hist', [])[-12:]
    header(ic("🎩") + "LLAMADA AL PADRINO", fg(214), "Pregunte sus dudas de los niveles · `nivel 6`, `nmap`, `logs`… · ENTER vacío o `colgar` para terminar")
    hi = PI.greeting(); print(); deliver_msg("padrino", hi); hist.append({"from": "padrino", "text": hi})
    while True:
        try: q = prompt_line("usted → Padrino", "~", "su duda")
        except KeyboardInterrupt: break
        if not q or q.lower() in ("colgar", "fin", "salir", "exit", "0") or is_back(q): break
        me_card(q[:400]); typing_indicator("El Padrino", 1.0)
        ans, src = PI.consult(q[:400], level_id, hist, PLAYER)
        hist.append({"from": "me", "text": q[:400]}); hist.append({"from": "padrino", "text": ans})
        speak_padrino(ans); msg_card("padrino", ans, {"groq": "IA · Groq", "openrouter": "IA · OpenRouter", "local": "sin conexión"}.get(src, "IA"))
    bye = random.choice(PI.DESPEDIDAS); speak_padrino(bye); msg_card("padrino", bye)
    PROFILE['padrino_hist'] = hist[-12:]; st = PROFILE.setdefault('stats', {}); st['padrino_dudas'] = st.get('padrino_dudas', 0) + 1; save_profile()

def padrino_event(kind, n=0, **ctx):
    """El Padrino te llama en los momentos importantes (no solo en la bienvenida)."""
    if not (SPEED > 0 or os.environ.get("GH_EVENTS") == "1") or not _settings().get('events', True): return
    seed = int(time.time() // 60) if kind == "consejo" else n
    pause("🎩 ¡Te llama El Padrino! ENTER para contestar...")
    incoming_call(PH.padrino_call(kind, CHAR, n, seed, **ctx))

def story_after(lvl, res):
    """Reacción del equipo y cierre de acto cuando completas sus 10 misiones."""
    if not res: return
    key, text = ST.reaction(res, mentor()); push_msg(key, text)
    if PROFILE.get('story'):
        print(); print(f"  {DARK}{'─' * (W - 4)}{R}"); print(f"  {DIM}{ic('📨')}MENSAJE DE TU MENTOR{R}"); deliver_msg(key, text, "tu mentor")
        a = act_of(lvl['id']); done = {int(k) for k in PROFILE['scores']}; ftag = f"fin{CHAR[0]}{a}"
        if a and set(act_lv(a)) <= done and ftag not in PROFILE.get('story_seen', []):
            PROFILE['story_seen'].append(ftag); pause("ENTER para ver el cierre del acto...")
            story_scene(f"FIN DEL ACTO {a} · {acts()[a - 1]['title']}", acts()[a - 1]['outro'], YELLOW, "🎬")
            padrino_event("acto", a, acto=acts()[a - 1]['title'])
            push_msg(mentor(), f"Acto {a} completado. " + (acts()[a]['intro'][0] if a < len(acts()) else "Misión cumplida, equipo."))
        seen_ = PROFILE.setdefault('story_seen', []); nd = len(PROFILE['scores']); rk = rank(); lr = PROFILE.get('last_rank')
        PROFILE['last_rank'] = rk; save_profile()
        if all(str(i) in PROFILE['scores'] for i in my_path()) and f"ruta_{CHAR}" not in seen_: seen_.append(f"ruta_{CHAR}"); padrino_event("ruta")
        elif lr and lr != rk and f"rango_{CHAR}_{rk}" not in seen_: seen_.append(f"rango_{CHAR}_{rk}"); padrino_event("rango", rango=rk)
        elif nd >= 12 and f"dispositivo_{CHAR}" not in seen_: seen_.append(f"dispositivo_{CHAR}"); padrino_event("dispositivo")   # tras llevar varios niveles: equipo "comprometido y rastreado"
        elif nd and nd % 5 == 0 and f"hito_{CHAR}_{nd}" not in seen_: seen_.append(f"hito_{CHAR}_{nd}"); padrino_event("hito", nd)
        dm = ST.DEEPWEB_MSG.get(lvl['id'])                                  # contacto de la deep web (Tor) o de I2P, una sola vez por nivel que lo presenta
        if dm and f"deepweb_{lvl['id']}" not in seen_:
            seen_.append(f"deepweb_{lvl['id']}"); key, texto = dm; red = "Tor · .onion" if key == "cebolla" else "I2P · .i2p"
            if SPEED > 0 or os.environ.get("GH_EVENTS") == "1":
                pause(f"{'🧅' if key == 'cebolla' else '🧄'} Mensaje entrante por red anónima… ENTER para ver..."); dark_msg_anim(red, ST.NPC[key]['name'], texto)
            push_msg(key, texto); save_profile()
    save_profile()

def sim_ctx():
    pl = visible_levels(); fo = first_open(); a = act_now()
    return {"mentor": mentor(), "player": PLAYER, "points": total_points(), "rank": rank(), "done": sum(1 for l in pl if str(l['id']) in PROFILE['scores']),
            "total": len(pl), "next_id": fo, "next_title": LEVEL_BY_ID[fo]['title'] if fo else "", "act": a, "act_title": acts()[a - 1]['title']}

def sim_chat():
    header(ic("💬") + f"CANAL #{ST.TEAM_NAME.lower()}", PURPLE, "Equipo simulado (sin conexión) · pista, siguiente, puntos, equipo, historia · voz = radio ON/OFF · padrino")
    inbox = PROFILE.setdefault('inbox', [])
    if not inbox: push_msg("nyx", f"Canal abierto, {PLAYER}. Aquí tienes a SOMBRA: pregunta lo que necesites."); inbox = PROFILE['inbox']
    for m in inbox[-6:]:
        h_ = time.strftime("%H:%M", time.localtime(m.get('t', time.time())))
        if m['from'] == "me": me_card(m['text'], h_)
        else: msg_card(m['from'] if m['from'] in ST.NPC else "nyx", m['text'], hora=h_, animate=False)
        m['read'] = True
    save_profile(); back_line()
    while True:
        msg = prompt_line("chat", "~")
        if is_back(msg): break
        if msg.lower() in ("voz", "audio", "radio"): toggle_team_voice(); continue
        if msg.lower() in ("padrino", "llamar padrino", "consulta"): padrino_consulta(); header(ic("💬") + f"CANAL #{ST.TEAM_NAME.lower()}", PURPLE, "de vuelta en el canal"); continue
        PROFILE['inbox'].append({"t": int(time.time()), "from": "me", "text": msg, "read": True}); me_card(msg)
        for key, txt in ST.sim_reply(msg, sim_ctx()):
            deliver_msg(key, txt)
            push_msg(key, txt); PROFILE['inbox'][-1]['read'] = True
    save_profile()

def sim_teams():
    header(ic("🏆") + "MARCADOR DE EQUIPOS", YELLOW, "Simulado sin conexión · conéctate a un árbitro para el CTF real")
    me_done = len(PROFILE['scores']); sim = ST.team_sim(PLAYER, me_done, level_points())
    rv = sim['rival']; mx = max(1, sim['team'], rv[2]); lines = []
    for name, pts, col in ((ST.TEAM_NAME, sim['team'], GREEN), (rv[0], rv[2], RED)):
        lines.append(f"{col}{BOLD}{name:<7}{R} {WHITE}{pts:>5} pts{R}  {col}{'█' * int(24 * pts / mx)}{R}")
    lines += ["", f"{GREY}Tu equipo {ST.TEAM_NAME}:{R}", f"{ic(UI_ICON['hacker'])}{GREEN}{PLAYER}{R} {YELLOW}{level_points()} pts{R} {DIM}· {me_done} niveles{R}"]
    for (nm, n, pts), key in zip(sim['rows'], ("nyx", "byte", "echo")):
        lines.append(f"{ic(ST.NPC[key]['icon'])}{fg(ST.NPC[key]['color'])}{nm}{R} {YELLOW}{pts} pts{R} {DIM}· {n} niveles{R}")
    box(ic("🏆") + f"{ST.TEAM_NAME} vs {rv[0]}", lines, YELLOW); pause("⬅ ENTER o 0 para volver...")

def _map_colors(): return dict(land=fg(238), home=fg(46) + BOLD, route=fg(39), target=fg(220) + BOLD, done=fg(46) + BOLD, text=fg(250), dim=fg(244), frame=fg(24), reset=R)

_WEB = {"srv": None, "port": 0}

def _serve_web(folder):
    """Servidor local mínimo (solo 127.0.0.1) para abrir la página en el navegador del móvil. Se cierra al salir del juego."""
    if _WEB["srv"]: return _WEB["port"]
    import http.server, functools, threading
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=folder))
    _WEB["srv"] = srv; _WEB["port"] = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return _WEB["port"]

def planet_build():
    """Genera (en silencio) mapa_misiones.html con los puntos de TUS misiones. Devuelve (ruta, carpeta web) o None."""
    if "mapa_html.py" in FALTAN or "mapa.py" in FALTAN or not CHAR: return None
    path = my_path(); done = {int(k) for k in PROFILE['scores']}; nxt = next((i for i in path if i not in done), None); seen = {}; ms = []
    for n, i in enumerate(path, 1):
        ci = city_of(i); k = seen.get(ci, 0); seen[ci] = k + 1
        name, lon, lat = MAP.CITIES[ci]; ang = math.radians(k * 137.5); rr = 0 if k == 0 else 4.2 * math.sqrt(k)
        ms.append({"id": i, "n": n, "title": LEVEL_BY_ID[i]['title'], "city": name, "lon": round(lon + rr * math.cos(ang) * 1.3, 2), "lat": round(max(-55, min(78, lat + rr * math.sin(ang))), 2),
                   "st": "done" if i in done else "cur" if i == nxt else "todo", "act": act_of(i) or 0})
    web = RT.WEB; os.makedirs(web, exist_ok=True); fn = os.path.join(web, "mapa_misiones.html")
    open(fn, "w", encoding="utf-8").write(MH.build(ms, f"Misiones de {PLAYER} · {CHARS[CHAR]['short']}", ST.ORG[CHAR]))
    sd = os.path.expanduser("~/storage/downloads")
    if os.path.isdir(sd):
        try: shutil.copy(fn, os.path.join(sd, "mapa_misiones.html"))
        except Exception: pass
    return fn, web, sd

def constancia_build():
    """Genera (en silencio) las constancias en PDF y perfil.html de TU camino. Devuelve la ruta del perfil o None."""
    if "constancia.py" in FALTAN or not CHAR: return None
    path = my_path(); sc = {}
    for _ in range(3):
        try: sc = dict(PROFILE['scores']); break
        except RuntimeError: time.sleep(0.05)
    lv = []
    for n, i in enumerate(path, 1):
        L = LEVEL_BY_ID[i]; r = sc.get(str(i))
        lv.append({"id": i, "n": n, "title": L['title'], "module": L['module'], "modname": MODULES.get(L['module'], {}).get('name', f"MÓDULO {L['module']}"),
                   "pts": int(r['pts']) if r else 0, "secs": int(r.get('secs', 0)) if r else 0, "done": r is not None})
    info = {"player": PLAYER, "char": CHAR, "char_name": CHARS[CHAR]['name'], "char_short": CHARS[CHAR]['short'], "mentor": ST.MENTOR.get(CHAR, "mentor"),
            "rank": rank(), "points": total_points(), "total": len(path), "levels": lv}
    web = RT.WEB; os.makedirs(web, exist_ok=True); sd = os.path.expanduser("~/storage/downloads")
    info["mod_meta"] = {k: {"color": v.get("color"), "desc": v.get("desc", "")} for k, v in MODULES.items()}
    return CO.build_all(info, web, [sd] if os.path.isdir(sd) else [], [RT.IMG, HERE, sd])

def cerebro_build():
    """Genera (en silencio) aprendizaje.html: métricas + red neuronal SOLO con los niveles que ya resolviste."""
    if "cerebro.py" in FALTAN or not CHAR: return None
    path = my_path(); sc = {}
    for _ in range(3):
        try: sc = dict(PROFILE['scores']); break
        except RuntimeError: time.sleep(0.05)
    lv = []
    for i in path:
        r = sc.get(str(i))
        if not r: continue                                  # lo no resuelto no se incluye: su información sigue bloqueada
        L = LEVEL_BY_ID[i]; m = MODULES[L['module']]
        lv.append({"id": i, "title": L['title'], "module": L['module'], "mod_name": _nice(m['name']), "color": "#%02x%02x%02x" % _xterm_rgb(m['color']),
                   "learn": list(L.get('learn', [])), "tools": list(level_tools(L)), "explain": [st['explain'] for st in L['steps'] if st.get('explain')],
                   "pts": int(r.get('pts', 0)), "secs": int(r.get('secs', 0)), "hints": int(r.get('hints', 0)), "fails": int(r.get('fails', 0)), "par": int(L.get('par', 90))})
    mods = {}
    for i in path:
        k = LEVEL_BY_ID[i]['module']; mods.setdefault(str(k), {"total": 0})["total"] += 1
    data = {"player": PLAYER, "char_short": CHARS[CHAR]['short'], "rank": rank(), "points": total_points(), "total": len(path), "levels": lv, "modules": mods}
    return CB.build(data, RT.WEB)

def _xterm_rgb(n):
    n = int(n)
    if n < 16: return [(0,0,0),(205,0,0),(0,205,0),(205,205,0),(0,0,238),(205,0,205),(0,205,205),(229,229,229),(127,127,127),(255,0,0),(0,255,0),(255,255,0),(92,92,255),(255,0,255),(0,255,255),(255,255,255)][n]
    if n >= 232: v = 8 + (n - 232) * 10; return (v, v, v)
    n -= 16; lv = [0, 95, 135, 175, 215, 255]; return (lv[n // 36], lv[(n // 6) % 6], lv[n % 6])

def cerebro_html():
    """Abre aprendizaje.html (métricas + red neuronal de lo aprendido) en el navegador."""
    if _falta("las métricas y la red neuronal", "cerebro.py"): pause(); return
    fn = cerebro_build()
    if not fn: pause(); return
    url = f"http://127.0.0.1:{_serve_web(RT.WEB)}/aprendizaje.html"; opened = False
    for c in (["termux-open-url", url], ["xdg-open", url]):
        if shutil.which(c[0]):
            try: subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); opened = True; break
            except Exception: pass
    box(ic("🧠") + "CEREBRO DE APRENDIZAJE", [f"{WHITE}Abierto en tu navegador:{R} {CYAN}{url}{R}" if opened else f"{WHITE}Abre esta dirección en el navegador:{R} {CYAN}{url}{R}",
        f"{GREY}Métricas (precisión, pistas, tiempo, dominio por tema) y una red neuronal con tus herramientas, niveles y temas.{R}",
        f"{GREY}Solo consulta lo que ya resolviste: el resto se desbloquea al superar cada nivel.{R}", f"{DIM}Se actualiza solo cada vez que avanzas.{R}"], PURPLE)
    pause()

def dashboard_build():
    """Genera (en silencio) dashboard.html: une en pestañas Mapa, Perfil, Aprendizaje y, si estás conectado
    a un árbitro (modo multijugador), la Comunidad (ranking + vincular Telegram). Devuelve (ruta, carpeta web) o None."""
    if "dashboard_html.py" in FALTAN or not CHAR: return None
    web = RT.WEB; os.makedirs(web, exist_ok=True)
    for fn_ in (planet_build, constancia_build, cerebro_build):
        try: fn_()
        except Exception: pass
    def _tab(icon, label, archivo, vacio):
        return {"icon": icon, "label": label, "url": archivo if os.path.exists(os.path.join(web, archivo)) else None, "empty": vacio}
    tabs = [_tab("🌍", "Mapa", "mapa_misiones.html", "El mapa aún no está disponible (resuelve al menos un nivel)."),
            _tab("📜", "Perfil", "perfil.html", "Tu perfil aún no está disponible."),
            _tab("🧠", "Aprendizaje", "aprendizaje.html", "Resuelve al menos un nivel para ver tu aprendizaje.")]
    if SERVER_URL and TOKEN: tabs.append({"icon": "👥", "label": "Comunidad", "url": f"http://{SERVER_URL}:{SERVER_PORT}/", "empty": ""})
    else: tabs.append({"icon": "👥", "label": "Comunidad", "url": None, "empty": "Conéctate a un árbitro (modo multijugador, menú principal) para ver el ranking de la comunidad y vincular tu Telegram."})
    if hasattr(DH, "pc_tab"):
        fo = first_open()
        tabs.append(DH.pc_tab([f"user@parrot:~$ whoami", f"{PLAYER}", "", f"user@parrot:~$ cat perfil.cfg",
            f"personaje : {CHARS[CHAR]['short']}", f"rango     : {rank()}", f"puntos    : {total_points()}",
            f"insignias : {len(PROFILE.get('badges', {}))}/{len(BADGES)}", "",
            f"user@parrot:~$ siguiente_mision", (f"[{fo:02d}] {LEVEL_BY_ID[fo]['title']}" if fo else "camino completo · revisa otros caminos con [V]"), "",
            "user@parrot:~$ _"]))
    if hasattr(DH, "phone_tab"):
        ph = PROFILE.get('phone', {})
        sms = []
        for e in ph.get('sms', [])[-8:]:
            s = PH.SMS_BY_ID.get(e.get('id')) if hasattr(PH, "SMS_BY_ID") else None
            if s: sms.append({"from": s.get('frm', '?'), "text": s.get('text', '')})
        calls = [{"name": c.get('who', '?'), "dur": (f"{c.get('dur', 0)}s" if c.get('dur') else c.get('state', ''))} for c in ph.get('calls', [])[-6:]]
        tabs.append(DH.phone_tab(sms, calls))
    fn = os.path.join(web, "dashboard.html")
    open(fn, "w", encoding="utf-8").write(DH.build({"title": f"Dashboard · {PLAYER}", "short": CHARS[CHAR]['short'], "player": PLAYER,
        "rank": rank(), "points": total_points(), "tabs": tabs}))
    sd = os.path.expanduser("~/storage/downloads")
    if os.path.isdir(sd):
        try: shutil.copy(fn, os.path.join(sd, "dashboard.html"))
        except Exception: pass
    return fn, web, sd

def dashboard_html():
    """Abre dashboard.html: mapa, perfil, aprendizaje y comunidad, todo en pestañas, en una sola página."""
    if _falta("el dashboard unificado", "dashboard_html.py"): pause(); return
    r = dashboard_build()
    if not r: pause(); return
    fn, web, sd = r
    url = f"http://127.0.0.1:{_serve_web(web)}/dashboard.html"; opened = False
    for c in (["termux-open-url", url], ["xdg-open", url]):
        if shutil.which(c[0]):
            try: subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); opened = True; break
            except Exception: pass
    box(ic("🧭") + "DASHBOARD · TODO EN UNO", [f"{WHITE}Abierto en tu navegador:{R} {CYAN}{url}{R}" if opened else f"{WHITE}Abre esta dirección en el navegador:{R} {CYAN}{url}{R}",
        f"{GREY}Pestañas: 🌍 Mapa · 📜 Perfil · 🧠 Aprendizaje · 👥 Comunidad {DIM}(si estás conectado a un árbitro){R}",
        f"{GREY}Copia también en Descargas: dashboard.html{R}" if os.path.isdir(sd) else f"{GREY}Archivo: {fn}{R}",
        f"{DIM}Se regenera solo cada vez que avanzas.{R}"], CYAN)
    pause()

_PB = {"busy": False}
def planet_auto():
    """Regenera el HTML solo, en segundo plano, cada vez que cambia tu progreso."""
    if _PB["busy"]: return
    _PB["busy"] = True
    def _w():
        for fn_ in (planet_build, constancia_build, cerebro_build, dashboard_build):
            try: fn_()
            except Exception as e:
                try: log_event("planet_auto", e)
                except Exception: pass
        _PB["busy"] = False
    threading.Thread(target=_w, daemon=True).start()

def planet_html():
    """Abre el planeta 3D + mapa plano (el HTML ya se genera solo; aquí se actualiza y se abre)."""
    if _falta("el planeta y el mapa en HTML", "mapa_html.py") or _falta("el planeta y el mapa en HTML", "mapa.py"): pause(); return
    r = planet_build()
    if not r: pause(); return
    fn, web, sd = r
    url = f"http://127.0.0.1:{_serve_web(web)}/mapa_misiones.html"; opened = False
    for c in (["termux-open-url", url], ["xdg-open", url]):
        if shutil.which(c[0]):
            try: subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); opened = True; break
            except Exception: pass
    box(ic("🌍") + "PLANETA Y MAPA DE MISIONES", [f"{WHITE}Abierto en tu navegador:{R} {CYAN}{url}{R}" if opened else f"{WHITE}Abre esta dirección en el navegador:{R} {CYAN}{url}{R}",
        f"{GREY}Arrastra el planeta para girarlo · toca un punto o una misión para centrarla · botón «Mapa plano».{R}",
        f"{GREY}Copia también en Descargas: mapa_misiones.html{R}" if os.path.isdir(sd) else f"{GREY}Archivo: {fn}{R}",
        f"{GREEN}● hecha{R}  {YELLOW}● siguiente{R}  {CYAN}● pendiente{R}   {DIM}Se regenera solo cada vez que avanzas.{R}"], CYAN)
    pause()

def _logo_dirs(): return [RT.IMG, HERE, os.path.expanduser("~/storage/downloads")]
def logo_setup():
    """Sube el logo (el icono de la academia) UNA sola vez: lo copia a la carpeta del juego y ya queda para siempre."""
    if _falta("el logo de las constancias", "constancia.py"): pause(); return False
    cands = []
    for d in (os.path.expanduser("~/storage/downloads"), os.path.expanduser("~/storage/dcim"), os.path.expanduser("~/storage/pictures"), os.path.expanduser("~/Download"), HERE, os.getcwd()):
        try:
            for f in os.listdir(d):
                if f.lower().endswith((".png", ".jpg", ".jpeg")) and not f.startswith("logo_academia"): cands.append(os.path.join(d, f))
        except Exception: pass
    cands = sorted(set(cands), key=lambda p: -os.path.getmtime(p))[:8]
    lines = [f"{WHITE}Sube el icono de la academia {BOLD}una sola vez{R}{WHITE}; se guarda y no vuelve a pedirse.{R}", f"{GREY}PNG (8 bits) o JPG, hasta ~1400 px. Mejor PNG con fondo transparente.{R}"]
    lines += [f"{YELLOW}{k}{R} {WHITE}{os.path.basename(p)}{R} {DIM}{os.path.dirname(p).replace(os.path.expanduser('~'), '~')}{R}" for k, p in enumerate(cands, 1)]
    if not cands: lines.append(f"{GREY}No encuentro imágenes. Si no ves tus archivos, ejecuta una vez: termux-setup-storage{R}")
    lines.append(f"{GREY}Elige un número, o escribe/pega la ruta del archivo. Enter = cancelar.{R}")
    header(ic("🖼") + "LOGO DE LA ACADEMIA", CYAN, "se sube una vez"); box(ic("📎") + "ELIGE TU LOGO", lines, CYAN)
    while True:
        o = prompt_line("logo", "~", "número o ruta").strip().strip("'\"")
        if not o or is_back(o): return False
        p = cands[int(o) - 1] if o.isdigit() and 1 <= int(o) <= len(cands) else os.path.expanduser(o)
        if not os.path.isfile(p): print(f"  {YELLOW}No encuentro ese archivo. Revisa la ruta.{R}"); continue
        web = RT.WEB; os.makedirs(web, exist_ok=True)
        img, msg = CO.load_logo(p, web)
        if not img: print(f"  {YELLOW}{msg}{R}"); continue
        ext = ".jpg" if p.lower().endswith((".jpg", ".jpeg")) else ".png"
        for e in (".png", ".jpg", ".jpeg"):
            for base_ in (RT.IMG, HERE):
                try: os.remove(os.path.join(base_, "logo_academia" + e))
                except OSError: pass
        shutil.copy(p, os.path.join(RT.IMG, "logo_academia" + ext)); print(f"\n  {GREEN}✔ Logo guardado: logo_academia{ext}{R} {GREY}· ya no se vuelve a pedir; saldrá en todas las constancias.{R}"); nap(1.2); return True

def perfil_html():
    """Perfil del alumno + constancias/diplomas en PDF (se generan solos al avanzar); lo abre en el navegador."""
    if _falta("las constancias y el perfil", "constancia.py"): pause(); return
    while True:
        r = constancia_build()
        if not r: pause(); return
        web = RT.WEB; url = f"http://127.0.0.1:{_serve_web(web)}/perfil.html"; opened = False
        for c in (["termux-open-url", url], ["xdg-open", url]):
            if shutil.which(c[0]):
                try: subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); opened = True; break
                except Exception: pass
        sd = os.path.expanduser("~/storage/downloads"); lg = r.get("logo", ""); sin = r.get("logo_path") is None
        lg_line = f"{GREEN}Logo de la academia: {os.path.basename(r['logo_path'])} ✔{R}" if lg == "ok" else f"{YELLOW}{lg}{R}" if lg != "sin logo" else f"{GREY}Aún sin logo: se usa el icono por defecto.{R}"
        box(ic("🎓") + "PERFIL Y CONSTANCIAS", [f"{WHITE}Abierto en tu navegador:{R} {CYAN}{url}{R}" if opened else f"{WHITE}Abre esta dirección en el navegador:{R} {CYAN}{url}{R}",
            f"{GREEN}{r['pdfs']} PDF(s){R} {GREY}· una constancia por TEMA completado y el diploma de tu RUTA completa.{R}", lg_line,
            f"{GREY}Descarga cada PDF o todas en .zip desde la página.{R}",
            f"{GREY}Copia en Descargas: GrowthHacking3_Constancias/{R}" if os.path.isdir(sd) else f"{GREY}Carpeta: {os.path.join(web, 'constancias')}{R}"], CYAN)
        if sin:                                         # la opción solo existe hasta que subes el logo
            print(f"  {YELLOW}L{R} {WHITE}🖼 Subir el logo de la academia{R} {DIM}(solo una vez){R}")
            o = prompt_line("perfil", "~", "L = logo · Enter = volver").lower()
            if o == "l" and logo_setup(): continue
        else: pause()
        return

def play_mission(lid):
    """Juega una misión de la campaña directamente (sin bloqueos ni «ver todos»)."""
    levels_panel(lid, once=True)

def story_map(a):
    """Mapa de misiones del acto: ciudades = misiones (✔ hechas, ★ siguiente); eliges una y se juega."""
    while True:
        lv = act_lv(a); done = {int(k) for k in PROFILE['scores']}; nxt = next((i for i in lv if i not in done), None); keys = "123456789A"
        mk = [(city_of(i), keys[k], "done" if i in done else "cur" if i == nxt else "todo") for k, i in enumerate(lv)]
        cols = max(36, min(64, W - 8)); rows = 13 if cols >= 50 else 10
        header(ic("🗺") + f"MAPA DE MISIONES · ACTO {a}: {acts()[a - 1]['title']}", PURPLE, ST.ORG[CHAR])
        for l in MAP.render(mk, cols, rows, _map_colors(), margin=MARGIN + max(2, (W - cols - 4) // 2)) if "mapa.py" not in FALTAN else []: print(l)
        print(f"  {GREEN}● hecha{R}  {YELLOW}★ siguiente{R}  {GREY}○ pendiente (todas se pueden jugar){R}\n")
        for k, i in enumerate(lv):
            L = LEVEL_BY_ID[i]; st = "✔" if i in done else "★" if i == nxt else "·"; col = GREEN if i in done else YELLOW if i == nxt else WHITE
            city = MAP.CITIES[city_of(i)][0] if "mapa.py" not in FALTAN else ""
            print(f"  {YELLOW}{keys[k]}{R} {col}{st}{R} {WHITE}{L['title'][:W - 34]}{R} {DIM}nivel {i} · {city}{R}")
        print(f"\n  {YELLOW}I{R} {WHITE}ver la intro del acto{R}   {YELLOW}W{R} {WHITE}planeta y mapa (HTML){R}")
        back_line(); o = prompt_line("mapa", "~", "misión (1-9, A) · I intro").lower()
        if is_back(o): return
        if o == "i": story_scene(f"ACTO {a} · {acts()[a - 1]['title']}", acts()[a - 1]['intro']); continue
        if o == "w": planet_html(); continue
        if o in list(keys[:len(lv)].lower()):
            play_mission(lv[keys.lower().index(o)]); continue

def show_story():
    while True:
        header(ic("📖") + "MODO HISTORIA", PURPLE, f"{ST.ORG[CHAR]} · {'ACTIVADO' if PROFILE.get('story') else 'DESACTIVADO'} · [T] activar/desactivar")
        done = {int(k) for k in PROFILE['scores']}; lines = []; nxt = first_open()
        for a_, act in enumerate(acts(), 1):
            lv = act_lv(a_); d = sum(1 for i in lv if i in done); seen = f"acto{CHAR[0]}{a_}" in PROFILE.get('story_seen', [])
            lines.append(f"{YELLOW}{a_}{R} {WHITE}{BOLD}ACTO {a_} · {act['title']}{R}  {bar(d / len(lv), 8, GREEN)} {GREY}{d}/{len(lv)}{R}" + (f" {GREEN}✔{R}" if d == len(lv) else ""))
        box(ic("🎞") + f"CAMPAÑA {CHARS[CHAR]['short'].upper()}", lines, PURPLE)
        if nxt: print(f"  {YELLOW}J{R} {WHITE}▶ Seguir: misión {nxt} · {LEVEL_BY_ID[nxt]['title'][:W - 30]}{R}")
        print(f"  {YELLOW}W{R} {WHITE}🌍 Ver el planeta y el mapa de misiones (HTML){R}")
        print(f"  {DIM}Número = abrir el mapa de misiones de ese acto (todas se pueden jugar).{R}")
        back_line(); o = prompt_line("historia", "~", "opción").lower()
        if is_back(o): break
        if o == "t": PROFILE['story'] = not PROFILE.get('story'); save_profile(); continue
        if o == "j" and nxt: play_mission(nxt); continue
        if o == "w": planet_html(); continue
        if o.isdigit() and 1 <= int(o) <= len(acts()): story_map(int(o)); continue

# ══════════════════════════════════════════════════════════════════
# TELÉFONO SIMULADO · mensajes que «se escriben», llamadas con timbre y vibración, SMS
# ══════════════════════════════════════════════════════════════════
def _settings(): return PROFILE.setdefault('settings', {"sound": True, "vibrate": True, "events": True, "tts": True})
def _tmpl_resolve(marcador):
    """Texto de cada marcador {…} de una línea (de pantalla o de voz): {name} = tu alias, {saludo} = según la hora."""
    if marcador == "name": return (PLAYER or "hacker").split()[0]
    if marcador == "saludo":
        hr = int(time.strftime("%H")); return "Buenos días" if hr < 12 else "Buenas tardes" if hr < 20 else "Buenas noches"
    return ""
def _T(t):
    """Personaliza el texto para mostrarlo en pantalla: {name} = tu alias, {saludo} = según la hora."""
    return t.replace("{saludo}", _tmpl_resolve("saludo")).replace("{name}", _tmpl_resolve("name"))

def _phone(): return PROFILE.setdefault('phone', {"sms": [], "calls": [], "drills_ok": 0, "drills": 0})
def _events_on(): return bool(_settings().get('events', True)) and (SPEED > 0 or os.environ.get("GH_EVENTS") == "1")

def stream_text(text, indent=4, color=WHITE):
    """Muestra el texto palabra a palabra, como cuando una IA escribe su respuesta."""
    for line in wrap(text, W - indent - 4):
        sys.stdout.write(' ' * (MARGIN + indent) + color)
        for i, wd in enumerate(line.split()):
            sys.stdout.write(("" if i == 0 else " ") + wd); sys.stdout.flush()
            nap(random.uniform(0.025, 0.075) + (0.16 if wd[-1:] in ".,:;?!" else 0))
        sys.stdout.write(R + "\n"); sys.stdout.flush()

def typing_indicator(name, secs):
    if SPEED == 0: return
    for i in range(max(1, int(secs / 0.25))):
        sys.stdout.write(f"\r{' ' * MARGIN}  {DIM}{name} está escribiendo {'·' * (i % 3 + 1)}{' ' * 3}{R}"); sys.stdout.flush(); nap(0.25)
    sys.stdout.write("\r" + " " * (W + MARGIN) + "\r")

def notif_available(): return bool(shutil.which("termux-notification"))

def android_notify(title, text, kind="msg"):
    """Notificación real de Android (Termux:API) con icono. Si no hay termux-api, no pasa nada."""
    if not _settings().get('notif', True) or SPEED == 0 or not notif_available(): return False
    icon = {"sms": "sms", "call": "call", "msg": "message"}.get(kind, "message")
    cmd = ["termux-notification", "--id", f"gh_{kind}", "--title", title, "--content", text[:180], "--icon", icon,
           "--group", "growthhacking", "--priority", "high"]
    if not player_cmds(asset("msg.wav")) and _settings().get('sound', True): cmd.append("--sound")   # sin reproductor: que suene el sistema
    try: subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return True
    except Exception: return False

def tone_pattern(text, kind="msg"):
    """Vibración corta según el tono del mensaje: urgente/alerta = tres toques, pregunta/aviso = dos, normal = uno suave."""
    t = (text or "").lower()
    if kind == "sms" and not text: return [60, 60]
    if t.count("!") or any(w in t for w in ("urgente", "alerta", "ahora", "cuidado", "peligro", "bloquead", "inmediat", "ya!", "rápido", "rapido", "comprometid")): return [45, 45, 45]
    if "?" in t or any(w in t for w in ("recuerda", "revisa", "aviso", "ojo", "nuevo", "pista")): return [45, 45]
    return [35]

def notify(kind="msg", title=None, text=None):
    """Sonido + vibración + notificación del sistema (msg / sms / call)."""
    play_sound("sms.wav" if kind == "sms" else "msg.wav")
    vibrate_pattern(tone_pattern(text, kind), gap=90)
    android_notify(title or {"sms": "Nuevo SMS", "call": "Llamada entrante"}.get(kind, "Nuevo mensaje"), text or "GrowthHacking 3.0 Academy", kind)

NPC_STYLE = {"padrino": ("╭╮╰╯", "│", "─"), "ia": ("┌┐└┘", "│", "─"), "nyx": ("╭╮╰╯", "│", "─"), "byte": ("┏┓┗┛", "┃", "━"), "echo": ("╔╗╚╝", "║", "═"),
             "cebolla": ("┌┐└┘", "┊", "┄"), "ajo": ("┌┐└┘", "┊", "┄")}   # cada compañero con su marco

def msg_card(key, text, label=None, hora=None, animate=True):
    """Tarjeta de chat del equipo: marco, color y avatar propios de cada compañero; el texto aparece palabra a palabra."""
    n = ST.NPC[key]; (tl, tr, bl, br), v, hz = (NPC_STYLE[key][0][0], NPC_STYLE[key][0][1], NPC_STYLE[key][0][2], NPC_STYLE[key][0][3]), NPC_STYLE[key][1], NPC_STYLE[key][2]
    c = fg(n['color']); bw = max(24, min(W - 12, 50)); hora = hora or time.strftime("%H:%M")
    head = f" {ic(n['icon'])}{c}{BOLD}{n['name']}{R}{c} {DIM}{n['role']}{R}{c}" + (f" {DIM}· {label}{R}{c}" if label else "") + " "
    pad = max(1, bw + 2 - vlen(head)); sp = " " * MARGIN
    print(f"{sp}  {c}{tl}{hz}{head}{hz * pad}{tr}{R}")
    for line in wrap(text, bw):
        sys.stdout.write(f"{sp}  {c}{v}{R} "); words = line.split()
        for i, wd in enumerate(words):
            sys.stdout.write(("" if i == 0 else " ") + f"{WHITE}{wd}{R}"); sys.stdout.flush()
            if animate: nap(random.uniform(0.02, 0.06) + (0.12 if wd[-1:] in ".,:;?!" else 0))
        sys.stdout.write(" " * (bw - vlen(line)) + f" {c}{v}{R}\n"); sys.stdout.flush()
    print(f"{sp}  {c}{bl}{hz}{DIM}{hora}{R}{c}{hz * max(1, bw + 1 - len(hora))}{br}{R}")

def me_card(text, hora=None):
    """Tu mensaje: burbuja verde alineada a la derecha."""
    bw = max(16, min(W - 20, 36)); ls = wrap(text, bw); w = max(vlen(x) for x in ls); hora = hora or time.strftime("%H:%M")
    ind = " " * (MARGIN + max(2, W - w - 8)); g = GREEN
    print(f"{ind}{g}╭{'─' * (w + 2)}╮{R}")
    for x in ls: print(f"{ind}{g}│{R} {WHITE}{x}{R}{' ' * (w - vlen(x))} {g}│{R}")
    print(f"{ind}{g}╰{'─' * max(1, w + 1 - len(hora) - 2)}{DIM}{hora} ✓✓{R}{g}─╯{R}")

def team_voice_on(): return bool(_settings().get('team_voice', True)) and _cfg('sound') and SPEED > 0

def toggle_team_voice():
    s = _settings(); s['team_voice'] = not s.get('team_voice', True); save_profile()
    if not s['team_voice']: stop_voice()
    print(f"\n  {GREEN + '🔊 Voz del equipo por radio: ACTIVADA' if s['team_voice'] else RED + '🔇 Voz del equipo por radio: DESACTIVADA'}{R}")

def speak_team(key, text):
    """Voz por radio de un mensaje del equipo (ElevenLabs con efecto de radio; si no, la voz del móvil). Se activa y desactiva."""
    if not team_voice_on(): return None
    stop_voice(); raw = text + " Cambio."; t = _T(raw).strip()      # raw (con {name}/{saludo} si los hay) para la voz, t resuelto para el archivo/hash
    return play_voice(f"eq_{key}_{hashlib.sha1(t.encode()).hexdigest()[:8]}", raw, _pitch(key), voice=key, fx="radio")

def deliver_msg(key, text, label=None):
    """Un mensaje del equipo: «escribiendo…», aviso con sonido y vibración, la voz por radio y la tarjeta del compañero con el texto apareciendo."""
    n = ST.NPC[key]
    typing_indicator(n['name'], min(2.0, 0.6 + len(text) / 110))
    if not team_voice_on(): notify("msg", f"{n['name']} · {n['role']}", text)      # con voz no se lanzan más procesos (sonido, vibración, aviso): menos riesgo de que Android cierre Termux
    speak_team(key, text)
    msg_card(key, text, label)

def _wait_line(timeout):
    """Espera una línea de teclado hasta 'timeout' s. Devuelve None si no se escribe nada."""
    if SPEED == 0: return input("")
    try:
        import select
        r, _, _ = select.select([sys.stdin], [], [], timeout)
        return sys.stdin.readline().strip() if r else None
    except Exception: return input("")

PH_W = 38
_BAT = {"t": 0, "v": 87}
def _battery():
    """Último valor conocido; se refresca en segundo plano para no hacer esperar al teléfono."""
    if SPEED > 0 and time.time() - _BAT["t"] > 300 and shutil.which("termux-battery-status") and not _BAT.get("busy"):
        _BAT["busy"] = True; _BAT["t"] = time.time()
        def upd():
            try: _BAT["v"] = int(json.loads(subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=6).stdout)["percentage"])
            except Exception: pass
            _BAT["busy"] = False
        import threading; threading.Thread(target=upd, daemon=True).start()
    return _BAT["v"]

def _status_bar():
    s = _settings(); b = _battery()
    left = f"{WHITE}{BOLD}{time.strftime('%H:%M')}{R}"
    icons = ("🔔" if s.get('sound', True) else "🔇") + ("📳" if s.get('vibrate', True) else "")
    right = f"{icons} {GREEN}▂▄▆█{R} {GREEN if b > 30 else RED}{b}%{R}🔋"
    return left + ' ' * max(1, PH_W - 4 - vlen(left) - vlen(right)) + right

def _ph_row(txt, color=GREY):
    return f"{color}│{R} {txt}{' ' * max(0, PH_W - 4 - vlen(txt))} {color}│{R}"

def phone_screen(lines, color=GREY):
    """Dibuja un móvil: marco, muesca, barra de estado, pantalla y barra de inicio. Devuelve cuántas filas ocupa."""
    pad = ' ' * max(0, (W - PH_W) // 2); inner = PH_W - 2
    rows = [f"{color}╭{'─' * inner}╮{R}", _ph_row(center(f"{DARK}▔▔▔▔ ● ▔▔▔▔{R}", PH_W - 4), color), _ph_row(_status_bar(), color)]
    rows += [_ph_row(l, color) for l in lines]
    rows += [_ph_row(center(f"{DARK}━━━━━━━━━{R}", PH_W - 4), color), f"{color}╰{'─' * inner}╯{R}"]
    for r in rows: print(pad + r)
    return len(rows)

def _phone_box(title, who, number, lines, color, ripple=False):
    """Pantalla de llamada / SMS / buzón dentro de un móvil. Con ripple=True deja una fila para animar el timbre."""
    av = (re.sub(r"[\W_]", "", who) or "?")[0].upper(); cw = PH_W - 4
    body = [center(f"{DIM}{title}{R}", cw), "", center(f"{color}╭───╮{R}", cw), center(f"{color}│ {BOLD}{av}{R}{color} │{R}", cw), center(f"{color}╰───╯{R}", cw),
            center(f"{BOLD}{WHITE}{who}{R}", cw), center(f"{GREY}{number}{R}", cw), ""]
    r_idx = len(body) if ripple else None
    if ripple: body.append(center(f"{GREEN}📞{R}", cw))
    body += [center(l.strip(), cw) if vlen(l.strip()) < cw else l.strip() for l in lines]
    n = phone_screen(body, color)
    return (n, 3 + r_idx) if ripple else n

def _ripple_row(k, color=GREEN):
    k %= 4; txt = f"{color}{'(' * k} 📞 {')' * k}{R}" if k else f"{color}📞{R}"
    return ' ' * MARGIN + ' ' * max(0, (W - PH_W) // 2) + _ph_row(center(txt, PH_W - 4), color)

def _wait_line_anim(timeout, up, color=GREEN):
    """Espera una línea de teclado animando las ondas del timbre. None si no se escribe nada."""
    if SPEED == 0: return input("")
    try:
        import select
        end = time.time() + timeout; k = 0
        while time.time() < end:
            r, _, _ = select.select([sys.stdin], [], [], 0.45)
            if r: return sys.stdin.readline().strip()
            k += 1; sys.stdout.write(f"\x1b7\x1b[{up}A\r{_ripple_row(k, color)}\x1b8"); sys.stdout.flush()
        return None
    except Exception: return _wait_line(timeout)

# ── pantalla de computadora (monitor) y animaciones de escaneo/mensajes ──
MON_W = min(W, 72)

def _mon_row(txt, color=GREY):
    return f"{color}│{R} {txt}{' ' * max(0, MON_W - 4 - vlen(txt))} {color}│{R}"

def pc_screen(lines, color=GREY, label="pantalla"):
    """Dibuja un monitor: barra de título con semáforo de ventana, cuerpo y base. Devuelve cuántas filas ocupa."""
    pad = ' ' * max(0, (W - MON_W) // 2); inner = MON_W - 2
    rows = [f"{color}╔{'═' * inner}╗{R}", _mon_row(f"{RED}●{R} {YELLOW}●{R} {GREEN}●{R}  {DIM}{label}{R}", color), f"{color}╟{'─' * inner}╢{R}"]
    rows += [_mon_row(l, color) for l in lines]
    rows += [f"{color}╚{'═' * inner}╝{R}", center(f"{DARK}╲{'▁' * max(1, inner // 3)}╱{R}", MON_W)]
    for r in rows: print(pad + r)
    return len(rows)

def _anim_frame(render, frames=1, pause=0.15):
    """Redibuja `frames` veces usando render() -> list[str]; en pruebas (SPEED=0) solo pinta el último frame."""
    n = 1 if SPEED == 0 else frames
    for i in range(n):
        if i: clear()
        pc_screen(render(i, n), CYAN if i < n - 1 else GREEN, "monitor")
        if i < n - 1: nap(pause)

def wifi_scan_anim(aps):
    """aps = [(ssid, señal_dbm, cifrado)]. Anima la barra de señal de cada red hasta su valor final."""
    def render(i, n):
        shown = [center(f"{BOLD}{WHITE}📡 wifi0 · escaneando redes…{R}", MON_W - 4), ""]
        for ssid, sig, cif in aps:
            frac = min(1.0, (i + 1) / n)
            col = RED if cif == "WEP" or cif == "ABIERTA" else CYAN
            shown.append(f" {WHITE}{ssid:<14}{R} {bar(frac, 10, col)} {DIM}{sig} dBm {cif}{R}")
        return shown
    _anim_frame(render, frames=4, pause=0.18)

def bt_scan_anim(devices):
    """devices = [(nombre, mac, modo, emparejado)]. Revela un dispositivo Bluetooth a la vez."""
    def render(i, n):
        shown = [center(f"{BOLD}{WHITE}🔷 bluetoothctl · scan on…{R}", MON_W - 4), ""]
        k = max(1, round((i + 1) * len(devices) / n))
        for nombre, mac, modo, par in devices[:k]:
            col = RED if modo == "visible" and par == "no" else GREY
            shown.append(f" {col}{nombre:<16}{R} {DIM}{mac}{R} {modo}")
        return shown
    _anim_frame(render, frames=max(2, len(devices)), pause=0.25)

def sdr_wave_anim(freq_label, ancho=0):
    """Dibuja un «waterfall» ASCII de espectro SDR que se va llenando, centrado en freq_label (ej. '433.92 MHz')."""
    bloques = "▁▂▃▄▅▆▇█"; rng = random.Random(hash(freq_label) & 0xffff)
    def render(i, n):
        shown = [center(f"{BOLD}{WHITE}📶 SDR · {freq_label}{R}", MON_W - 4), ""]
        filas = max(1, round((i + 1) * 6 / n))
        for _ in range(filas):
            shown.append("".join(rng.choice(bloques) if rng.random() > 0.55 else " " for _ in range(min(50, MON_W - 6))))
        return shown
    _anim_frame(render, frames=6, pause=0.12)

def dark_msg_anim(red, remitente, texto):
    """Notificación de un mensaje entrante desde una red anónima (Tor/.onion o I2P/.i2p), dentro del móvil."""
    icono = "🧅" if red.lower().startswith("tor") else "🧄"
    try: notify("msg", f"{icono} Mensaje por {red}", texto)
    except Exception: pass
    lines = [center(f"{DIM}MENSAJE ENTRANTE · {red}{R}", PH_W - 4), "", center(f"{YELLOW}{icono} {remitente}{R}", PH_W - 4), ""]
    lines += [center(l.strip(), PH_W - 4) if vlen(l.strip()) < PH_W - 4 else l.strip() for l in textwrap.wrap(texto, PH_W - 6)]
    lines += ["", center(f"{DIM}(ficticio · laboratorio){R}", PH_W - 4)]
    phone_screen(lines, PURPLE)

def run_screen_anim(kind, out):
    """Despacha la animación según st['screen'] antes de imprimir la salida simulada del paso."""
    try:
        if kind == "wifi_scan": wifi_scan_anim([("OficinaLab", -45, "WPA3"), ("Invitados", -60, "WPA2"), ("CamaraVieja", -71, "WEP"), ("CafeLibre", -66, "ABIERTA")])
        elif kind == "bt_scan": bt_scan_anim([("Auriculares-Ana", "11:22:33:44:55:01", "oculto", "si"), ("Altavoz-Sala", "11:22:33:44:55:02", "visible", "no"),
                                              ("Teclado-Luis", "11:22:33:44:55:03", "visible", "si"), ("Reloj-Marta", "11:22:33:44:55:04", "oculto", "si")])
        elif kind == "sdr_wave": sdr_wave_anim("433.92 MHz" if "433" in " ".join(out) else "1090 MHz")
        elif kind == "msg_onion": dark_msg_anim("Tor · .onion", "buzon-seguro.onion", "Mensaje recibido en el servicio onion de laboratorio. Verificado y sin adjuntos.")
        elif kind == "msg_i2p": dark_msg_anim("I2P · .i2p", "labdemo.i2p", "Eepsite de laboratorio: conexión establecida por un túnel garlic.")
    except Exception: pass

# ── volumen ──
def vol_info():
    if not shutil.which("termux-volume"): return None
    try: return {d['stream']: d for d in json.loads(subprocess.run(["termux-volume"], capture_output=True, text=True, timeout=4).stdout)}
    except Exception: return None

def vol_step(delta):
    """Sube (+1) o baja (-1) el volumen de música, timbre y notificaciones. Devuelve el estado o None."""
    info = vol_info()
    if not info: return None
    for st in ("music", "ring", "notification"):
        d = info.get(st)
        if not d: continue
        v = max(0, min(d['max_volume'], d['volume'] + delta * max(1, round(d['max_volume'] / 8))))
        try: subprocess.run(["termux-volume", st, str(v)], timeout=4)
        except Exception: pass
    return vol_info()

def volume_screen():
    while True:
        info = vol_info(); cw = PH_W - 4; lines = ["", center(f"{BOLD}{WHITE}🔊 VOLUMEN{R}", cw), ""]
        if info:
            for st, nm in (("music", "Multimedia"), ("ring", "Timbre"), ("notification", "Notific.")):
                d = info.get(st)
                if d: lines.append(f" {WHITE}{nm:<10}{R} {bar(d['volume'] / max(1, d['max_volume']), 10, GREEN)} {DIM}{d['volume']}/{d['max_volume']}{R}")
        else: lines += [center(f"{YELLOW}Control no disponible{R}", cw), center(f"{DIM}pkg install termux-api{R}", cw), center(f"{DIM}Usa los botones físicos{R}", cw)]
        lines += ["", center(f"{DIM}[+] subir [-] bajar [m] mute{R}", cw), ""]
        clear(); print(); phone_screen(lines, CYAN); print(); back_line()
        o = prompt_line("volumen", "~").lower().strip()
        if is_back(o): return
        if o in ("+", "up", "s", "subir"): vol_step(1); play_sound("msg.wav")
        elif o in ("-", "down", "b", "bajar"): vol_step(-1); play_sound("msg.wav")
        elif o == "m" and info:
            for st in ("music", "ring", "notification"):
                try: subprocess.run(["termux-volume", st, "0"], timeout=4)
                except Exception: pass

class _Hang(Exception): pass

def leave_voicemail(call, why):
    ph = _phone(); first = _T(call['steps'][0]['say']); vp = call.get('voice', call['id'])
    ph['vm'] = (ph.get('vm', []) + [{"id": call['id'], "voice": vp, "who": call['who'], "number": call['number'], "t": int(time.time()), "read": False,
                "text": first, "dur": max(4, len(first) // 13), "learn": call.get('learn', ''), "scam": call.get('kind', 'scam') == 'scam'}])[-30:]
    notify("sms", f"Buzón de voz · {call['who']}", first)
    print(); box(ic("🎙") + "NUEVO MENSAJE DE VOZ", [f"{YELLOW}{BOLD}{call['who']}{R} {DIM}dejó un mensaje ({_mmss(ph['vm'][-1]['dur'])}){R}",
                                                  f"{DIM}Escúchalo en [L] Teléfono → [V] Buzón{R}"], YELLOW)

def _con_sun(call):
    """Todas las llamadas del equipo terminan con una máxima (de «El arte de la guerra» o del Código Bushido, sin repetirse). Los simulacros de estafa la muestran en pantalla al final."""
    if call.get('kind', 'scam') == 'scam' or any('Sun Tzu' in (s_.get('say') or '') for s_ in call['steps']): return call
    q = ST.sun_quote(call['id'], state=PROFILE.get('sun_state')); c = dict(call); c['steps'] = list(call['steps']) + [dict(say=ST.sun_attribution(q))]
    return c

def incoming_call(call):
    """Llamada entrante: timbre y vibración, contestar / rechazar / silenciar; en llamada: voz, contador y colgar.
    Si no contestas, queda un mensaje en el buzón de voz. Devuelve 'answered', 'rejected' o 'missed'."""
    call = _con_sun(call)
    if el_on():                                           # mientras suena el timbre, se generan las voces de la llamada
        try:
            vp0 = call.get('voice', call['id']); fx0 = EL.fx_for(vp0); items = []
            for s in call['steps']:
                raw = s.get('say')
                if not raw: continue
                items.append((_T(raw), vp0, fx0))                          # línea completa (sirve si ya está, p.ej. generada por el admin)
                if "{" in raw:                                             # y cada trozo FIJO suelto, para que se recicle entre jugadores
                    items += [(seg, vp0, fx0) for seg in EL.split_template(raw) if not (seg.startswith("{") and seg.endswith("}"))]
            EL.prefetch(items[:8])
        except Exception: pass
    name = call['who']; silent = False; state = "missed"; scam = call.get('kind', 'scam') == 'scam'
    android_notify(f"Llamada de {name}", call['number'], "call")
    t_ring = time.time()
    for ring in range(1, 7):
        clear(); print(); N, r = _phone_box("LLAMADA ENTRANTE", f"{name}", call['number'],
                   [center(f"{GREEN}[A]{R} contestar  {RED}[R]{R} rechazar", PH_W - 4), center(f"{CYAN}[S]{R} silenciar  {DIM}[+/-] volumen{R}", PH_W - 4)], GREEN, ripple=True)
        if not silent:
            play_sound("ring.wav"); vibrate_pattern([700, 500, 700])
        print(f"  {GREEN}{'🔔' if not silent else '🔕'} Sonando… {_mmss(time.time() - t_ring)} {'📳' if _settings().get('vibrate') and not silent else ''}  {DIM}{'🔇 sin sonido · ' if not _settings().get('sound') else ''}{'📴 sin vibración' if not _settings().get('vibrate') else ''}{R}")
        sys.stdout.write(f"  {YELLOW}[?]{R} ENTER/A contestar · R rechazar {GREEN}›{R} "); sys.stdout.flush()
        ans = _wait_line_anim(4.0, N - r + 1)
        if ans is None: continue
        a = ans.strip().lower()[:1]
        if a in ("+", "-"): vol_step(1 if a == "+" else -1); continue
        if a == "s": silent = True; stop_sound(); continue
        if a in ("", "a", "c", "1"): state = "answered"; break        # ENTER también contesta
        if a in ("r", "x", "2", "0"): state = "rejected"; break
    stop_sound(); stop_voice()
    ph = _phone(); entry = {"t": int(time.time()), "who": name, "id": call['id'], "state": state}
    if state != "answered":
        print(f"\n  {GREY}{'Llamada rechazada.' if state == 'rejected' else 'Llamada perdida.'}{R}"); vibrate(120); nap(0.8)
        ph['calls'] = (ph.get('calls', []) + [entry])[-30:]; leave_voicemail(call, state); save_profile(); nap(1.2); return state
    t0 = time.time(); _CALL["on"] = True
    clear(); print(); _phone_box("EN LLAMADA", f"{ic('📞')}{name}", call['number'],
                                 [center(f"{GREEN}● conectada{R}", PH_W - 4), center(f"{DIM}[0]+ENTER 📵 colgar{R}", PH_W - 4)], GREEN); print()
    _hint = {"v": False, "s": False}
    if _cfg('sound') and SPEED > 0: print(f"  {DIM}🔊 La voz sale por el volumen multimedia: súbelo con los botones del móvil.{R}")
    ok = True; asked = False; hung = False; vp = call.get('voice', call['id']); npc = call.get('npc') or (call['id'] if call['id'] in ("nyx", "byte", "echo") else None)
    try:
        for i, st in enumerate(call['steps'], 1):
            n_ = ST.NPC.get(npc) if npc else None
            print(f"  {GREEN}⏱ {_mmss(time.time() - t0)}{R}  {DIM}[0] 📵 colgar{R}")
            _reap_all()
            typing_indicator(name.split(" ·")[0], 0.5)
            proc = play_voice(f"{vp}_{i}", st['say'], _pitch(call['id']), voice=vp, fx=EL.fx_for(vp))        # texto crudo (con {name}/{saludo} si los hay): play_voice recicla lo fijo y solo sintetiza lo variable
            print(f"  {fg(n_['color']) if n_ else YELLOW}{BOLD}{name.split(' ·')[0]}{R}")
            stream_text(_T(st['say']), 4, WHITE)
            _src, _err = _VOICE.get("src"), _VOICE.get("err")
            if not _hint["s"] and SPEED > 0 and _cfg('sound'):
                if _src in ("el", "file"): _hint["s"] = True; print(f"  {DIM}🎙 voz realista{' ElevenLabs' if _src == 'el' else ''}{R}")
                elif _err: _hint["s"] = True; print(f"  {YELLOW}⚠ ElevenLabs: {_err}{R} {DIM}→ se usa la voz del móvil{R}")
            wait_voice(proc, 45, t0)
            if proc is None and _cfg('sound') and not _hint["v"] and SPEED > 0:
                _hint["v"] = True; print(f"  {DIM}🔇 Sin voz: genera los audios (python generar_voces.py) o instala termux-api para que el móvil lea la llamada.{R}")
            if st.get('opts'):
                asked = True; print()
                for k, (lbl, _, _) in enumerate(st['opts'], 1): print(f"   {YELLOW}{k}{R} {WHITE}{lbl}{R}")
                print(f"   {RED}0{R} {WHITE}📵 Colgar{R}")
                while True:
                    c = prompt_line("llamada", "~", f"⏱ {_mmss(time.time() - t0)} · tu respuesta (1-{len(st['opts'])} · 0 colgar)")
                    if c.strip() in ("+", "-"): vol_step(1 if c.strip() == "+" else -1); continue
                    if c.strip().lower() in ("0", "h", "colgar"): raise _Hang()
                    if c.isdigit() and 1 <= int(c) <= len(st['opts']): break
                lbl, good, fb = st['opts'][int(c) - 1]; ok = ok and good
                print(); box(ic("✅" if good else "❌") + ("BIEN HECHO" if good else "CUIDADO"), wrap(fb, W - 10), GREEN if good else RED)
                if not good: vibrate(250); play_sound("fail.wav")
            print()
        wait_voice(play_voice(f"{vp}_fin"), 8)
    except (_Hang, KeyboardInterrupt, EOFError):
        hung = True; stop_voice(); print()
        if scam and ok:
            asked = True
            box(ic("📵") + "COLGASTE", wrap("Colgar es siempre una respuesta válida ante una llamada sospechosa: no debes explicaciones. Si dudas, cuelga y llama tú al número oficial.", W - 10), GREEN)
    _CALL["on"] = False
    dur = int(time.time() - t0)
    play_sound("hangup.wav"); vibrate(120)
    print(); box(ic("📵") + "LLAMADA FINALIZADA", [f"{WHITE}{name}{R}", f"{GREEN}⏱ Duración: {BOLD}{_mmss(dur)}{R}" + (f" {DIM}(colgaste tú){R}" if hung else f" {DIM}(la otra persona colgó){R}")], GREY)
    if call.get('learn'): box(ic("🎓") + "LO QUE APRENDES", wrap(call['learn'], W - 10), CYAN)
    if scam:
        _q = ST.sun_quote(call['id'], ST.SUN_SCAM, state=PROFILE.get('sun_state')); box(ic("⚔") + ST.sun_title(_q), wrap("«" + _q + "»", W - 10), YELLOW)
    entry['ok'] = ok if asked else None; entry['dur'] = dur; ph['calls'] = (ph.get('calls', []) + [entry])[-30:]
    if asked:
        ph['drills'] = ph.get('drills', 0) + 1; ph['drills_ok'] = ph.get('drills_ok', 0) + (1 if ok else 0)
    save_profile(); check_badges(); pause("ENTER para volver...")
    return state

def voicemail_box():
    """Buzón de voz: llamadas perdidas o rechazadas dejan aquí su mensaje."""
    while True:
        ph = _phone(); lst = ph.get('vm', [])
        rows = []
        for k, e in enumerate(reversed(lst[-7:]), 1):
            rows.append(f"{YELLOW}{k}{R} {YELLOW + '●' + R if not e['read'] else ' '} {(BOLD + WHITE) if not e['read'] else GREY}{e['who'][:14]:<14}{R} {DIM}{time.strftime('%H:%M', time.localtime(e['t']))} {_mmss(e['dur'])}{R}")
        cw = PH_W - 4
        clear(); print(); phone_screen([center(f"{BOLD}{WHITE}🎙 BUZÓN DE VOZ{R}", cw), center(f"{DIM}{sum(1 for e in lst if not e['read'])} sin escuchar{R}", cw), ""] + (rows or [center(f"{GREY}Sin mensajes{R}", cw)]) + ["", center(f"{DIM}número = escuchar · d1 = borrar{R}", cw)], PURPLE); print()
        back_line(); o = prompt_line("buzón", "~", "número").lower()
        if is_back(o): return
        view = list(reversed(lst[-7:]))
        if o.startswith("d") and o[1:].strip().isdigit() and 1 <= int(o[1:]) <= len(view):
            lst.remove(view[int(o[1:]) - 1]); save_profile(); continue
        if not (o.isdigit() and 1 <= int(o) <= len(view)): continue
        e = view[int(o) - 1]; e['read'] = True; save_profile()
        while True:
            clear(); print(); _phone_box("MENSAJE DE VOZ", f"{ic('🎙')}{e['who']}", f"{e['number']} · {time.strftime('%d/%m %H:%M', time.localtime(e['t']))}", [center(f"{DIM}duración {_mmss(e['dur'])}{R}", W - 6)], PURPLE); print()
            t0 = time.time(); proc = play_voice(f"{e['voice']}_1", e['text'], _pitch(e['id']), voice=e['voice'], fx=EL.fx_for(e['voice']))
            stream_text(e['text'], 4, WHITE); wait_voice(proc, 45, t0); print()
            if e.get('learn') and e.get('scam'): box(ic("🎓") + "LO QUE APRENDES", wrap(e['learn'] + " Un mensaje de voz sospechoso se borra y no se devuelve la llamada a ese número.", W - 10), CYAN)
            print(f"  {YELLOW}[R]{R} {WHITE}repetir{R}   {YELLOW}[D]{R} {WHITE}borrar{R}"); back_line()
            r = prompt_line("buzón", "~").lower()
            if r == "r": continue
            if r == "d": lst.remove(e); save_profile()
            break

def receive_sms(sms, show=True):
    """SMS entrante: aviso con sonido y vibración; queda en la bandeja del teléfono."""
    ph = _phone(); ph['sms'] = (ph.get('sms', []) + [{"id": sms['id'], "t": int(time.time()), "read": False, "done": None}])[-40:]
    notify("sms", f"SMS · {sms['frm']}", _T(sms['text'])); save_profile()
    if show:
        print(); box(ic("📩") + "NUEVO SMS", [f"{YELLOW}{BOLD}{sms['frm']}{R}", f"{WHITE}{_T(sms['text'])[:W - 12]}{'…' if len(_T(sms['text'])) > W - 12 else ''}{R}",
                                          f"{DIM}Ábrelo en [L] Teléfono → SMS{R}"], YELLOW)

def bubble(text, hora, color=PURPLE, width=26):
    """Burbuja de mensaje recibido (alineada a la izquierda)."""
    toks = [t if len(t) <= width else None for t in text.split()]
    if None in toks:                                   # palabras largas (URLs): se parten para caber en el móvil
        text = " ".join(" ".join(t[i:i + width] for i in range(0, len(t), width)) for t in text.split())
    ls = wrap(text, width); w = max(vlen(x) for x in ls)
    out = [f"{color}╭{'─' * (w + 2)}╮{R}"] + [f"{color}│{R} {WHITE}{x}{R}{' ' * (w - vlen(x))} {color}│{R}" for x in ls]
    out.append(f"{color}╰─{DIM}{hora}{R}{color}{'─' * max(1, w + 1 - len(hora))}╯{R}")
    return out

def open_sms(entry):
    s = PH.SMS_BY_ID[entry['id']]; entry['read'] = True; clear(); print()
    typing_indicator(s['frm'], 1.2)
    hora = time.strftime("%H:%M", time.localtime(entry['t']))
    phone_screen([center(f"{DIM}SMS{R}", PH_W - 4), center(f"{BOLD}{WHITE}{s['frm']}{R}", PH_W - 4), ""] + bubble(_T(s['text']), hora) + [""], PURPLE)
    if not s.get('opts'): save_profile(); pause(); return
    print()
    for k, (lbl, _, _) in enumerate(s['opts'], 1): print(f"   {YELLOW}{k}{R} {WHITE}{lbl}{R}")
    if entry.get('done') is not None: print(f"\n  {GREY}Ya respondiste este SMS ({'bien' if entry['done'] else 'mal'}).{R}"); pause(); return
    while True:
        c = prompt_line("sms", "~", "qué haces (1-3)")
        if c.isdigit() and 1 <= int(c) <= len(s['opts']): break
    lbl, good, fb = s['opts'][int(c) - 1]; entry['done'] = good; ph = _phone()
    ph['drills'] = ph.get('drills', 0) + 1; ph['drills_ok'] = ph.get('drills_ok', 0) + (1 if good else 0)
    print(); box(ic("✅" if good else "❌") + ("BIEN HECHO" if good else "CUIDADO"), wrap(fb, W - 10), GREEN if good else RED)
    if not good: vibrate(250); play_sound("fail.wav")
    if s.get('learn'): box(ic("🎓") + "LO QUE APRENDES", wrap(s['learn'], W - 10), CYAN)
    save_profile(); check_badges(); pause()

def sms_inbox():
    while True:
        ph = _phone(); lst = ph.get('sms', [])
        header(ic("✉") + "SMS", PURPLE, "Número para abrir")
        if not lst: box(ic("📭") + "BANDEJA VACÍA", [f"{GREY}Aún no hay mensajes. Llegarán mientras juegas, o pide un simulacro en el teléfono.{R}"], PURPLE)
        rows = []
        for k, e in enumerate(reversed(lst[-8:]), 1):
            s = PH.SMS_BY_ID[e['id']]; st = f"{GREEN}✓{R}" if e.get('done') else f"{RED}✗{R}" if e.get('done') is False else f"{YELLOW}●{R}" if not e['read'] else " "
            rows.append(f"{YELLOW}{k}{R} {st} {(BOLD + WHITE) if not e['read'] else GREY}{s['frm'][:12]:<12}{R} {DIM}{_T(s['text'])[:PH_W - 24]}…{R}")
        if rows:
            clear(); print(); phone_screen([center(f"{BOLD}{WHITE}💬 MENSAJES{R}", PH_W - 4), ""] + rows + [""], PURPLE); print()
        back_line(); o = prompt_line("sms", "~", "número")
        if is_back(o): return
        if o.isdigit() and 1 <= int(o) <= len(rows): open_sms(list(reversed(lst[-8:]))[int(o) - 1])

def vibration_diagnostic():
    """Prueba la vibración paso a paso y activa el plan B (por notificación) si termux-vibrate no funciona."""
    header(ic("📳") + "DIAGNÓSTICO DE VIBRACIÓN", CYAN, "Sigue las instrucciones y responde con s / n")
    termux = os.path.exists('/data/data/com.termux'); s = _settings(); sv = shutil.which("termux-vibrate")
    print(f"  {'✓' if sv else '✗'} termux-vibrate: {sv or 'NO encontrado'}")
    print(f"  {'✓' if shutil.which('termux-notification') else '✗'} termux-notification: {shutil.which('termux-notification') or 'NO encontrado'}\n")
    if not (sv or shutil.which("termux-notification")):
        print(f"  {YELLOW}Instala: pkg install termux-api  y la app «Termux:API» (misma fuente que Termux: F-Droid).{R}"); pause(); return
    if sv:
        print(f"  {WHITE}Prueba 1 · termux-vibrate (1 s)… sostén el móvil.{R}")
        try:
            r = subprocess.run(["termux-vibrate", "-d", "1000", "-f"], capture_output=True, text=True, timeout=8)
            if r.returncode or r.stderr.strip(): print(f"  {RED}Error ({r.returncode}): {r.stderr.strip()[:120]}{R}")
        except subprocess.TimeoutExpired: print(f"  {RED}Se quedó colgado: la app Termux:API no responde (¿instalada? ¿sin restricción de batería?).{R}")
        except Exception as e: print(f"  {RED}Error: {e}{R}")
        if prompt_line("vibra", "~", "¿Vibró? (s/n)").lower().startswith("s"):
            s['vib_notif'] = False; save_profile(); print(f"\n  {GREEN}✓ Vibración directa OK.{R}"); nap(1.5); return
    if shutil.which("termux-notification"):
        print(f"\n  {WHITE}Prueba 2 · vibración por notificación…{R}"); vibrate_notif([700, 300, 700]); nap(2.5)
        if prompt_line("vibra", "~", "¿Vibró ahora? (s/n)").lower().startswith("s"):
            s['vib_notif'] = True; save_profile(); print(f"\n  {GREEN}✓ Listo: el juego vibrará por notificación.{R}"); nap(1.8); return
    print(f"\n  {YELLOW}No vibró. Revisa en Android:{R}")
    for t in ("Ajustes → Apps → Termux:API → Permisos y Notificaciones: todo permitido.",
              "Ajustes → Batería → Termux y Termux:API → «Sin restricciones».",
              "Que el móvil no esté en No molestar y la vibración del sistema esté activa.",
              "Abre una vez la app Termux:API y reinicia Termux; prueba a mano: termux-vibrate -d 1000 -f"):
        print(f"  {GREY}· {t}{R}")
    pause()

def phone_settings():
    while True:
        s = _settings(); header(ic("⚙") + "AJUSTES DEL TELÉFONO", CYAN, "Número para activar/desactivar")
        hap = haptics_available(); termux = os.path.exists('/data/data/com.termux')
        lines = [f"{YELLOW}1{R} {WHITE}Sonido{R}        {GREEN + 'ACTIVADO' if s.get('sound') else RED + 'DESACTIVADO'}{R}",
                 f"{YELLOW}2{R} {WHITE}Vibración{R}     {GREEN + 'ACTIVADA' if s.get('vibrate') else RED + 'DESACTIVADA'}{R}",
                 f"{YELLOW}3{R} {WHITE}Eventos al azar{R} (llamadas y SMS mientras juegas)  {GREEN + 'SÍ' if s.get('events', True) else RED + 'NO'}{R}",
                 f"{YELLOW}4{R} {WHITE}Probar timbre y vibración{R}", f"{YELLOW}5{R} {WHITE}Diagnóstico de sonido{R} {DIM}(prueba cada reproductor y guarda el que suena){R}",
                 f"{YELLOW}6{R} {WHITE}Notificaciones del sistema{R} (icono + aviso de Android)  {GREEN + 'ACTIVADAS' if s.get('notif', True) else RED + 'DESACTIVADAS'}{R}",
                 f"{YELLOW}7{R} {WHITE}Probar notificación{R}",
                 f"{YELLOW}9{R} {WHITE}Diagnóstico de vibración{R} {DIM}(prueba y arregla){R}  {DIM}modo: {'notificación' if s.get('vib_notif') else 'directo'}{R}",
                 f"{YELLOW}A{R} {WHITE}Voz del equipo por radio{R} (mensajes de TRANSMISIÓN · EQUIPO y chat)  {GREEN + 'ACTIVADA' if s.get('team_voice', True) else RED + 'DESACTIVADA'}{R}",
                 f"{YELLOW}8{R} {WHITE}Voz del móvil{R} (lee las llamadas si no hay audio en voz/)  {GREEN + 'SÍ' if s.get('tts', True) else RED + 'NO'}{R}"]
        box(ic("🔧") + "OPCIONES", lines, CYAN)
        diag = [f"{GREEN if hap else RED}{'✓' if hap else '✗'}{R} {WHITE}Vibración del móvil:{R} {'termux-vibrate encontrado' if hap else 'termux-vibrate NO encontrado'}"]
        if termux and not hap: diag += [f"{YELLOW}Instala: pkg install termux-api{R}", f"{YELLOW}y la app «Termux:API» (F-Droid o Play Store). Dale permiso y reinicia Termux.{R}"]
        elif not termux: diag += [f"{DIM}Fuera de Termux no hay motor de vibración: se muestra el icono 📳 en pantalla.{R}"]
        pl = player_cmds(asset("ring.wav")); play = bool(pl)
        diag.append(f"{GREEN if play else RED}{'✓' if play else '✗'}{R} {WHITE}Reproductor:{R} {', '.join(c[0] for c in pl) if play else 'ninguno'}" + (f" {DIM}(usa {_settings().get('player')}){R}" if _settings().get('player') else ""))
        if termux and not play: diag.append(f"{YELLOW}Instala: pkg install play-audio{R}")
        pc_ = proc_count()
        if pc_ >= 0: diag.append(f"{GREEN if pc_ < 20 else YELLOW if pc_ < 28 else RED}{'✓' if pc_ < 20 else '⚠'}{R} {WHITE}Procesos de Termux:{R} {pc_} {DIM}(Android 12+ cierra la app con señal 9 si pasan de ~32){R}")
        tt = _tts_bin(); diag.append(f"{GREEN if tt else YELLOW}{'✓' if tt else '–'}{R} {WHITE}Voz sintética de respaldo (TTS):{R} " + (f"{tt} encontrado" + (" (voz neuronal, más fluida)" if tt == "piper" else "") if tt else ("no disponible (pkg install termux-api)" if termux else "no disponible (instala: espeak-ng, o pip install piper-tts + modelo de voz)") + "; sin esto y sin caché de ElevenLabs, las llamadas quedan mudas"))
        na = notif_available()
        diag.append(f"{GREEN if na else RED}{'✓' if na else '✗'}{R} {WHITE}Notificaciones:{R} {'termux-notification encontrado' if na else 'termux-notification NO encontrado'}")
        if termux and not na: diag.append(f"{YELLOW}Instala: pkg install termux-api · y permite notificaciones a «Termux:API».{R}")
        print(); box(ic("🩺") + "DIAGNÓSTICO", diag, YELLOW)
        back_line(); o = prompt_line("ajustes", "~", "opción")
        if is_back(o): save_profile(); return
        if o == "1": s['sound'] = not s.get('sound', True)
        elif o == "2": s['vibrate'] = not s.get('vibrate', True)
        elif o == "3": s['events'] = not s.get('events', True)
        elif o == "4": play_sound("ring.wav", True); vibrate_pattern([600, 600]); print(f"\n  {GREEN}🔔 Probando… (si no suena o no vibra, revisa el diagnóstico){R}"); nap(2.5); stop_sound()
        elif o == "5": sound_diagnostic()
        elif o == "6": s['notif'] = not s.get('notif', True)
        elif o == "9": vibration_diagnostic()
        elif o == "8": s['tts'] = not s.get('tts', True)
        elif o == "a": s['team_voice'] = not s.get('team_voice', True)
        elif o == "7":
            ok_ = android_notify("GrowthHacking 3.0 Academy", "Prueba de notificación: ¡funciona!", "msg"); notify("msg", "GrowthHacking 3.0 Academy", "Prueba")
            print(f"\n  {GREEN if ok_ else YELLOW}{'🔔 Notificación enviada: mira la barra de Android.' if ok_ else 'No se pudo enviar (¿termux-api y notificaciones activadas?).'}{R}"); nap(2)
        save_profile()

_UNLOCKED = {"v": False}

# ══════════════════════════════════════════════════════════════════
# GRAPHENEOS · SEGURIDAD MÓVIL, IMEI/TRIANGULACIÓN Y CAMBIO DE EQUIPO
# ══════════════════════════════════════════════════════════════════
def _gen_imei(rnd=random):
    return "35" + "".join(str(rnd.randint(0, 9)) for _ in range(13))                 # 14 dígitos + 1 ficticios, formato IMEI (15 dígitos)

def _gen_number(rnd=random):
    return f"+52 322 {rnd.randint(100, 999)} {rnd.randint(1000, 9999)}"

def _device_state():
    """Estado simulado del equipo: IMEI, número y cuántas veces lo has cambiado. Persistente en el perfil."""
    d = _phone().setdefault('device', {})
    if 'imei' not in d: d.update(os="GrapheneOS", imei=_gen_imei(), sim=_gen_number(), changes=0)
    return d

def graphene_screen():
    """Pantalla educativa: qué es GrapheneOS y qué protege de verdad en seguridad y anonimato móvil (nada se activa de verdad)."""
    d = _device_state()
    header(ic("🛡") + "GRAPHENEOS · SEGURIDAD DEL DISPOSITIVO", CYAN, "simulación educativa · capa de seguridad del móvil del juego")
    box(ic("📱") + "ESTE DISPOSITIVO (simulado)",
        [f"{GREY}Sistema:{R} {WHITE}{d['os']}{R} {DIM}(fork de Android endurecido, sin servicios de Google por defecto){R}",
         f"{GREY}IMEI:{R} {YELLOW}{d['imei']}{R} {DIM}(identifica el HARDWARE: no cambia aunque cambies de SIM){R}",
         f"{GREY}Número / SIM:{R} {WHITE}{d['sim']}{R}  {GREY}Cambios de equipo:{R} {WHITE}{d['changes']}{R}"], CYAN)
    box(ic("🔐") + "QUÉ PROTEGE DE VERDAD (educativo)", [
        f"{WHITE}• Sandbox de Google Play{R} {DIM}(capa de compatibilidad opcional, aislada como una app más, sin privilegios de sistema){R}",
        f"{WHITE}• Permisos por app{R} {DIM}(red, sensores y almacenamiento con alcance; cada app pide, tú decides){R}",
        f"{WHITE}• Arranque verificado + Auditor{R} {DIM}(atestación remota: detecta si el firmware o el sistema fueron alterados){R}",
        f"{WHITE}• hardened_malloc{R} {DIM}(asignador de memoria reforzado contra exploits de corrupción de memoria){R}",
        f"{WHITE}• Secure Element + PIN de coacción{R} {DIM}(claves protegidas en hardware; un PIN señuelo puede borrar datos sensibles){R}",
        f"{WHITE}• Sin telemetría de fábrica{R} {DIM}(menos superficie de rastreo desde el propio sistema){R}"], GREEN)
    box(ic("⚠") + "LO QUE NINGÚN SISTEMA OPERATIVO PUEDE OCULTAR", [
        f"{WHITE}El IMEI identifica el equipo ante la red del operador: ningún sistema, por endurecido que esté, lo esconde de la antena a la que te conectas.{R}",
        f"{WHITE}Cambiar solo la SIM cambia tu número, pero la antena sigue viendo el mismo IMEI: no te hace anónimo frente al operador.{R}",
        f"{WHITE}Para cortar el vínculo hace falta cambiar AMBOS (SIM y equipo), y aun así dejar de repetir las mismas cuentas y hábitos.{R}"], RED)
    pause("⬅ ENTER o 0 para volver...")

def imei_map_screen():
    """Simulación educativa de triangulación por antenas e IMEI, con mapa ASCII (ficticio, con fines didácticos)."""
    d = _device_state(); rnd = random.Random(int(hashlib.sha1(d['imei'].encode()).hexdigest()[:8], 16))
    Wg, Hg = 15, 7
    torres = [(rnd.randint(1, Wg - 2), rnd.randint(1, Hg - 2)) for _ in range(3)]
    px, py = rnd.randint(1, Wg - 2), rnd.randint(1, Hg - 2)
    header(ic("🗺") + "TRIANGULACIÓN POR ANTENAS (simulado)", RED, f"IMEI {d['imei']} · antenas cercanas del operador (ficticio)")
    for y in range(Hg):
        row = "  "
        for x in range(Wg):
            hit = next((i for i, t in enumerate(torres) if t == (x, y)), None)
            row += f"{YELLOW}{BOLD}{hit + 1}{R} " if hit is not None else (f"{RED}{BOLD}▲{R} " if (x, y) == (px, py) else f"{DARK}·{R} ")
        print(row)
    print()
    lines = []
    for i, (tx, ty) in enumerate(torres):
        dist = round((((tx - px) ** 2 + (ty - py) ** 2) ** 0.5) * 180 + rnd.randint(20, 90), 1)
        lines.append(f"{YELLOW}{i + 1}{R} {WHITE}Torre {i + 1}{R} {DIM}dist. estimada ~{dist} m · señal {rnd.randint(-95, -60)} dBm{R}")
    box(ic("📡") + "ANTENAS QUE VEN TU EQUIPO (ficticio)", lines, RED)
    box(ic("⚠") + "QUÉ ENSEÑA ESTE MAPA", [
        f"{WHITE}Tres antenas que miden la misma señal pueden cruzar distancias y estimar una posición: eso es triangulación.{R}",
        f"{WHITE}Un «IMSI-catcher»/Stingray se hace pasar por una antena legítima para forzar justo esto. No hay app que lo neutralice: detectarlo, reportarlo o usar modo avión son las defensas reales a tu alcance.{R}",
        f"{YELLOW}{BOLD}▲ = posición estimada de ESTE IMEI.{R} {WHITE}Cambiar de SIM no mueve la marca: el IMEI es del equipo, no de la línea.{R}"], RED)
    pause("⬅ ENTER o 0 para volver...")

def phone_records_screen():
    """Sábanas telefónicas (CDR): el registro histórico de llamadas/SMS y antena por evento que entrega el OPERADOR, no el equipo."""
    d = _device_state(); rnd = random.Random(int(hashlib.sha1((d['sim'] + 'cdr').encode()).hexdigest()[:8], 16))
    contactos = [("Nyx", "+52 322 410 1021"), ("Byte", "+52 322 552 3390"), ("Echo", "+52 322 667 8812"),
                 ("El Padrino", "línea privada"), ("número desconocido", "+52 322 901 4477")]
    barrios = ["Centro", "Olas Altas", "Marina", "Versalles", "5 de Diciembre"]
    header(ic("📋") + "SÁBANAS TELEFÓNICAS (simulado)", YELLOW, f"registro del operador para {d['sim']} · se entrega con orden judicial")
    lines = []; base = time.time() - rnd.randint(2, 20) * 86400
    for i in range(8):
        t = base + i * rnd.randint(1800, 14400); nombre, numero = contactos[rnd.randint(0, len(contactos) - 1)]
        tipo = rnd.choice(["llamada saliente", "llamada entrante", "SMS saliente", "SMS entrante"])
        dur = f"{rnd.randint(0, 4)}:{rnd.randint(10, 59):02d}" if "llamada" in tipo else "  -  "
        antena = f"Antena {rnd.randint(1, 9):02d} · {rnd.choice(barrios)}"
        lines.append(f"{DIM}{time.strftime('%d/%m %H:%M', time.localtime(t))}{R}  {WHITE}{nombre:<16}{R} {DIM}{numero:<16}{R} {YELLOW}{tipo:<17}{R} {dur:<6} {CYAN}{antena}{R}")
    box(ic("📞") + "REGISTRO (CDR) · 8 eventos más recientes", lines, YELLOW)
    box(ic("⚖") + "QUÉ SON LAS SÁBANAS TELEFÓNICAS (educativo)", [
        f"{WHITE}Es el historial que guarda el OPERADOR, no el teléfono: a quién llamaste, cuándo, cuánto duró y por qué antena pasó cada evento.{R}",
        f"{WHITE}Una autoridad las obtiene con orden judicial y sin tocar tu equipo; así reconstruye movimiento y red de contactos solo con metadatos.{R}",
        f"{WHITE}Es un registro HISTÓRICO (minutos, días, meses); la pantalla [T] de triangulación es en vivo. Una mira el pasado, la otra el presente.{R}",
        f"{YELLOW}{BOLD}Para tu OPSEC: cambiar de equipo y SIM no borra las sábanas ya generadas con el número anterior, y repetir los mismos contactos desde el número nuevo vuelve a delatar el patrón.{R}"], YELLOW)
    pause("⬅ ENTER o 0 para volver...")

def telegram_link_screen():
    """Vincula tu alias con tu cuenta de Telegram a través del árbitro (requiere estar conectado, modo multijugador).
    Así tu nombre aparece verificado (✓) en el ranking público de la comunidad, sin compartir más que tu alias."""
    header(ic("🔗") + "VINCULAR TELEGRAM", CYAN, "valida tu alias en el ranking de la comunidad")
    if not (SERVER_URL and TOKEN):
        box(ic("⚠") + "NECESITAS ESTAR CONECTADO", [f"{WHITE}Para vincular tu alias con Telegram hace falta estar conectado a un árbitro (modo multijugador).{R}",
            f"{GREY}Ve al menú principal → Equipos/marcador para conectarte, y vuelve aquí.{R}"], YELLOW); pause(); return
    r = api_post_auth("tg_start", {})
    if not r or "code" not in r:
        box(ic("✗") + "NO SE PUDO GENERAR EL CÓDIGO", [f"{WHITE}{LAST_ERR.get('msg') or 'El árbitro no respondió.'}{R}", f"{GREY}Prueba de nuevo en un momento.{R}"], RED); pause(); return
    code, bot, ttl = r["code"], r.get("bot", "ElPadrinoGrowth_bot"), r.get("ttl", 600)
    box(ic("🔗") + f"TU CÓDIGO: {code}", [
        f"{WHITE}1.{R} Abre Telegram y busca {CYAN}@{bot}{R} (o toca: {CYAN}https://t.me/{bot}?start={code}{R})",
        f"{WHITE}2.{R} Envíale: {YELLOW}/vincular {code}{R}",
        f"{WHITE}3.{R} Cuando confirme, tu alias «{PLAYER}» aparecerá con {GREEN}✓{R} verificado en el ranking de la comunidad (pestaña Comunidad del Dashboard, o la página pública del árbitro).",
        f"{DIM}El código vence en {ttl // 60} minutos. Solo se guarda tu alias y tu usuario de Telegram; nada más.{R}"], CYAN)
    pause()

def change_device_screen():
    """Cambiar de celular y SIM (simulado): genera un IMEI y un número nuevos y reinicia el estado de rastreo."""
    d = _device_state()
    header(ic("🔁") + "CAMBIAR DE CELULAR Y SIM", GREEN, "simulado · genera un equipo y una línea nuevos")
    box(ic("📱") + "DISPOSITIVO ACTUAL", [f"{GREY}IMEI:{R} {WHITE}{d['imei']}{R}", f"{GREY}Número:{R} {WHITE}{d['sim']}{R}", f"{GREY}Cambios hechos:{R} {WHITE}{d['changes']}{R}"], GREY)
    print(f"\n  {WHITE}Esto simula cambiar el equipo físico (IMEI nuevo) y la SIM (número nuevo).{R}")
    back_line(); o = prompt_line("dispositivo", "~", "¿confirmar? (s = sí · 0 = volver)").lower()
    if o != "s": return
    d['imei'], d['sim'], d['changes'] = _gen_imei(), _gen_number(), d['changes'] + 1; save_profile()
    print(); box(ic("✅") + "DISPOSITIVO CAMBIADO", [f"{GREY}IMEI nuevo:{R} {GREEN}{d['imei']}{R}", f"{GREY}Número nuevo:{R} {GREEN}{d['sim']}{R}",
        f"{DIM}Para que sirva de algo, deja también de usar las mismas cuentas, apps y hábitos del equipo anterior.{R}"], GREEN)
    pause("⬅ ENTER para volver...")

def recent_calls():
    ph = _phone(); cw = PH_W - 4; lines = [center(f"{BOLD}{WHITE}📞 RECIENTES{R}", cw), ""]
    for c in reversed(ph.get('calls', [])[-7:]):
        ic_ = {"answered": f"{GREEN}↙{R}", "rejected": f"{GREY}✕{R}", "missed": f"{RED}↙{R}"}.get(c['state'], " ")
        res = "" if c.get('ok') is None else f" {GREEN}✓{R}" if c['ok'] else f" {RED}✗{R}"
        lines.append(f"{ic_} {WHITE}{c['who'][:17]:<17}{R}{DIM}{time.strftime('%H:%M', time.localtime(c['t']))}{R}" + (f" {DIM}{_mmss(c['dur'])}{R}" if c.get('dur') else "") + res)
    if len(lines) == 2: lines.append(center(f"{GREY}Sin llamadas todavía{R}", cw))
    d, dok = ph.get('drills', 0), ph.get('drills_ok', 0)
    lines += ["", center(f"{YELLOW}🏁 Simulacros {dok}/{d}{R}", cw), ""]
    clear(); print(); phone_screen(lines, GREEN); print(); pause("⬅ ENTER o 0 para volver...")

def _cell(icon, label, badge=0):
    cw = 11; i = ic(icon).strip() or label[0]
    cells = [center(i, cw), center(f"{WHITE}{label}{R}", cw), center(f"{RED}{BOLD}● {badge}{R}" if badge else "", cw)]
    return [c + ' ' * max(0, cw - vlen(c)) for c in cells]

def phone_home():
    ph = _phone(); un = sum(1 for e in ph.get('sms', []) if not e['read']); nv = sum(1 for e in ph.get('vm', []) if not e['read'])
    missed = sum(1 for c in ph.get('calls', [])[-10:] if c['state'] == 'missed')
    apps = [("📞", "Recientes", missed), ("💬", "SMS", un), ("🎙", "Buzón", nv), ("🎓", "Simulacro", 0), ("📩", "SMS falso", 0), ("🔊", "Volumen", 0),
            ("🔧", "Ajustes", 0), ("📳", "Vibración", 0), ("🔔", "Notific.", 0)]
    cw = PH_W - 4; lines = ["", center(f"{BOLD}{WHITE}{time.strftime('%H:%M')}{R}", cw), center(f"{DIM}{time.strftime('%d/%m/%Y')} · {PLAYER[:14]}{R}", cw), ""]
    for r_ in range(3):
        cells = [_cell(*apps[r_ * 3 + c_]) for c_ in range(3)]
        for k in range(3): lines.append("".join(cells[c_][k] for c_ in range(3)))
    lines += [center(f"{DARK}─ ─ ─{R}", cw), center("   ".join(ic(x).strip() or "·" for x in ("📞", "💬", "🎙", "🔧")), cw)]
    clear(); print(); phone_screen(lines, GREEN); print()
    return apps

def phone_menu():
    if SPEED > 0 and not _UNLOCKED["v"]:
        cw = PH_W - 4
        for k, t in enumerate(("🔒", "🔓")):
            clear(); print(); phone_screen(["", "", center(f"{BOLD}{WHITE}{time.strftime('%H:%M')}{R}", cw), center(f"{DIM}{time.strftime('%d/%m/%Y')}{R}", cw), "", center(t, cw), "", center(f"{DIM}⌃ desliza para abrir{R}", cw), ""], GREEN); nap(0.18)
        _UNLOCKED["v"] = True
    while True:
        phone_home(); s = _settings()
        print(f"  {DIM}[1-9] abrir app · {YELLOW}P{R}{DIM} 🎩 consejo del Padrino · {YELLOW}C{R}{DIM} 🎩 consultarle dudas · {'🔊' if s.get('sound') else '🔇'} sonido · {'📳' if s.get('vibrate') else '📴'} vibración · {'🔔' if s.get('notif', True) else '🔕'} notificaciones{R}")
        print(f"  {DIM}{YELLOW}G{R}{DIM} 🛡 GrapheneOS · {YELLOW}T{R}{DIM} 🗺 triangulación por IMEI · {YELLOW}R{R}{DIM} 📋 sábanas telefónicas · {YELLOW}X{R}{DIM} 🔁 cambiar celular y SIM · {YELLOW}L{R}{DIM} 🔗 vincular Telegram{R}")
        back_line(); o = prompt_line("teléfono", "~").lower().strip()
        if is_back(o): return
        if o in ("+", "-"): vol_step(1 if o == "+" else -1); continue
        o = {"s": "2", "v": "3", "e": "4", "m": "5", "a": "7"}.get(o, o)
        if o == "1": recent_calls()
        elif o == "2": sms_inbox()
        elif o == "3": voicemail_box()
        elif o == "4": incoming_call(PH.CALL_BY_ID[random.choice(PH.SCAM_CALLS)])
        elif o == "5": receive_sms(PH.SMS_BY_ID[random.choice(PH.SCAM_SMS)]); nap(1.5)
        elif o == "6": volume_screen()
        elif o == "7": phone_settings()
        elif o == "8": vibration_diagnostic()
        elif o == "9": s['notif'] = not s.get('notif', True); save_profile(); android_notify("GrowthHacking 3.0 Academy", "Notificaciones activadas", "msg")
        elif o == "c": padrino_consulta()
        elif o == "g": graphene_screen()
        elif o == "t": imei_map_screen()
        elif o == "r": phone_records_screen()
        elif o == "x": change_device_screen()
        elif o == "l": telegram_link_screen()
        elif o == "p":                                  # El Padrino: un consejo nuevo cada vez (la 1.ª vez, la bienvenida)
            ph_ = _phone(); k_ = ph_.get('padrino_n', 0); ph_['padrino_n'] = k_ + 1; save_profile()
            incoming_call(PH.CALL_BY_ID[f"padrino_{CHAR}"] if k_ == 0 else PH.padrino_call("consejo", CHAR, 0, k_))

def adversary_event(cid):
    """Los adversarios reaccionan al cerrar sus casos: te llaman o te escriben (SIRENA, CLONADOR)."""
    ev = PH.ADV_EVENTS.get(cid)
    if not ev or not _events_on(): return
    kind, d = ev
    if kind == "call": pause("📞 ¡Te llaman! ENTER para ver la llamada..."); incoming_call(d)
    else: receive_sms(d); pause("ENTER para continuar... (abre el SMS en [L] Teléfono)")

def random_event():
    """Tras una misión: un SMS (40 %) o una llamada del equipo / de un estafador (20 %)."""
    if not _events_on() or not PROFILE.get('story'): return
    r = random.random()
    mn = ST.NPC[mentor()]['name']
    tc = [i for i in PH.TEAM_CALLS if PH.CALL_BY_ID[i]['who'].startswith(mn)]; ts = [i for i in PH.TEAM_SMS if PH.SMS_BY_ID[i]['frm'] == mn]   # el equipo que te escribe es tu mentor
    if r < 0.2:
        pool = tc + PH.SCAM_CALLS * 2
        pause("📞 ¡Te llaman! ENTER para ver la llamada...")
        incoming_call(PH.CALL_BY_ID[random.choice(pool)])
    elif r < 0.6:
        receive_sms(PH.SMS_BY_ID[random.choice(ts + PH.SCAM_SMS * 2)])

# ══════════════════════════════════════════════════════════════════
# CASA DE RECOMPENSAS · un White Hat rastrea al Black Hat «ESPECTRO»
# ══════════════════════════════════════════════════════════════════
import bounty as BO

def bounty_rank(cr): return [r for p, r in ((0, "Novato"), (1500, "Rastreador"), (5000, "Cazarrecompensas"), (10000, "Cazador de élite"), (15000, "Maestro cazador"), (24000, "Leyenda")) if cr >= p][-1]

def _bounty_adv_of(cid):
    for a in BO.ADVERSARIES:
        if cid in a['ids']: return a
    return BO.ADVERSARIES[0]

def bounty_vis_ids(a, show_all=None):
    """Casos de un adversario visibles según el camino (o todos si 'ver todos los niveles')."""
    sa = SHOW_ALL if show_all is None else show_all
    return [i for i in a['ids'] if sa or CHAR in LEVEL_BY_ID[i].get('paths', ('white', 'black', 'gray'))]

def _adv_done(alias):
    a = next(x for x in BO.ADVERSARIES if x['alias'] == alias); ids = bounty_vis_ids(a, False)
    return bool(ids) and all(str(i) in PROFILE.get('bounty', {}).get('cases', {}) for i in ids)

def bounty_menu():
    while True:
        bd = PROFILE.setdefault('bounty', {"cases": {}, "dossier": {}, "credits": 0}); cr = bd.get('credits', 0)
        if not isinstance(bd.get('dossier'), dict) or any(not isinstance(v, dict) for v in bd['dossier'].values()):
            bd['dossier'] = {BO.ALIAS: dict(bd['dossier'])} if isinstance(bd.get('dossier'), dict) and bd['dossier'] else {}
        vis = {a['alias']: bounty_vis_ids(a) for a in BO.ADVERSARIES}; allv = [i for v in vis.values() for i in v]
        header(ic("🎯") + "CASA DE RECOMPENSAS", RED, "Un White Hat ético rastrea a los Black Hats · todo ficticio · se entrega a las autoridades")
        ch = CHARS[CHAR]; tot = sum(LEVEL_BY_ID[i]['bounty'] for i in allv)
        box(ic("🏆") + f"SE BUSCAN · {sum(1 for a in BO.ADVERSARIES if vis[a['alias']])} ADVERSARIOS",
            [f"{GREY}Camino:{R} {WHITE}{ch['short']}{R}  {GREY}Casos:{R} {WHITE}{len(allv)}{R}  {GREY}Recompensa:{R} {YELLOW}{tot} cr{R}   {GREY}Tus créditos:{R} {GREEN}{cr} cr{R}   {GREY}Rango:{R} {YELLOW}{bounty_rank(cr)}{R}",
             f"{DIM}Regla de oro: reúne evidencia, cuida la cadena de custodia y entrega a las autoridades. NUNCA ataques de vuelta.{R}",
             f"{DIM}Cada camino ve sus casos. [V] en el menú principal muestra todos.{R}"], RED)
        for a in BO.ADVERSARIES:
            ids = vis[a['alias']]
            if not ids: continue
            dn = sum(1 for i in ids if str(i) in bd['cases'])
            lines = [f"{WHITE}{a['crime']} (ficticio){R}  {DIM}{dn}/{len(ids)} casos{R}" + (f"  {GREEN}¡CAPTURADO!{R}" if dn == len(ids) else "")]
            for k, i in enumerate(ids):
                c = LEVEL_BY_ID[i]; done = str(i) in bd['cases']; ok = k == 0 or str(ids[k - 1]) in bd['cases']
                mk = f"{GREEN}✓{R}" if done else f"{YELLOW}▶{R}" if ok else f"{GREY}🔒{R}"
                lines.append(f"{mk} {YELLOW}[{i}]{R} {WHITE if ok else GREY}{c['title'].split(' · ', 1)[-1]}{R} {DIM}· {c['difficulty']} · {c['bounty']} cr{R}" + (f" {GREEN}(+{bd['cases'][str(i)]}){R}" if done else ""))
            print(); box(ic(a['icon']) + f"{a['alias']}", lines, PURPLE)
        dos = bd.get('dossier', {}); dl = []
        for a in BO.ADVERSARIES:
            d = dos.get(a['alias'], {})
            if d: dl.append(f"{CYAN}{BOLD}{a['alias']}{R}"); dl += [f"  {YELLOW}{k}:{R} {WHITE}{v}{R}" for k, v in d.items()]
        print(); box(ic("🗂") + "EXPEDIENTES", dl or [f"{GREY}Sin indicios todavía. Resuelve el primer caso de un adversario.{R}"], CYAN)
        back_line(); o = prompt_line("recompensas", "~", f"caso ({min(allv)}-{max(allv)})" if allv else "opción")
        if is_back(o): return
        if not o.isdigit() or int(o) not in allv: continue
        cid = int(o); adv = _bounty_adv_of(cid); ids = vis[adv['alias']]; k = ids.index(cid)
        if k and str(ids[k - 1]) not in bd['cases']:
            print(f"\n  {YELLOW}Caso bloqueado: resuelve antes el caso {ids[k - 1]} ({adv['alias']}).{R}"); nap(1.6); continue
        c = LEVEL_BY_ID[cid]
        res = play_level(c)
        if not res: continue
        dossier = res.pop('dossier', [])
        old = PROFILE['scores'].get(str(cid))
        if not old or res['pts'] >= old['pts']: PROFILE['scores'][str(cid)] = res
        for campo, valor in dossier: bd['dossier'].setdefault(adv['alias'], {})[campo] = valor
        if str(cid) not in bd['cases']:
            reward = int(c['bounty'] * min(1.0, res['pts'] / 100)); bd['cases'][str(cid)] = reward; bd['credits'] = bd.get('credits', 0) + reward
            print(); box(ic("💰") + "RECOMPENSA COBRADA", [f"{GREEN}{BOLD}+{reward} créditos{R} {DIM}(de {c['bounty']} · proporcional a tu puntuación){R}",
                                                       f"{GREY}Total: {bd['credits']} cr · Rango: {YELLOW}{bounty_rank(bd['credits'])}{R}"], GREEN)
            last = cid == ids[-1]
            push_msg("nyx", f"Caso {cid} cerrado: +{reward} cr. " + (f"El caso {adv['alias']} queda cerrado. Gran trabajo." if last else "Vamos a por el siguiente indicio."))
            save_profile(); check_badges(); pause("ENTER para continuar..."); adversary_event(cid)
        save_profile(); check_badges(); pause("ENTER para volver a la casa de recompensas...")

# ══════════════════════════════════════════════════════════════════
# CHAT Y PVP
# ══════════════════════════════════════════════════════════════════
# Cifrado extremo a extremo del chat de equipo: la clave se deriva de un secreto que vive SOLO en
# este código fuente (nunca viaja al árbitro) + el nombre del equipo. El servidor únicamente guarda
# quién escribió y cuándo — jamás el contenido. Solo librería estándar (hashlib/hmac), sin dependencias.
_CHAT_SECRET = "growthhacking30-academy-chat-v1"   # cambia esto para «rotar» la clave de todos los equipos

def _chat_key(team):
    return hashlib.sha256(f"{_CHAT_SECRET}:{team}".encode()).digest()

def _chat_keystream(key, nonce, length):
    out, counter = b"", 0
    while len(out) < length:
        out += hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest(); counter += 1
    return out[:length]

def cifrar_chat(team, texto):
    key = _chat_key(team); data = texto.encode("utf-8"); nonce = _secrets.token_bytes(12)
    ct = bytes(a ^ b for a, b in zip(data, _chat_keystream(key, nonce, len(data))))
    tag = hmac.new(key, nonce + ct, hashlib.sha256).digest()[:10]
    return base64.urlsafe_b64encode(nonce + ct + tag).decode()

def descifrar_chat(team, blob):
    try:
        raw = base64.urlsafe_b64decode(blob.encode()); nonce, tag, ct = raw[:12], raw[-10:], raw[12:-10]
        key = _chat_key(team)
        if not hmac.compare_digest(hmac.new(key, nonce + ct, hashlib.sha256).digest()[:10], tag): return None
        return bytes(a ^ b for a, b in zip(ct, _chat_keystream(key, nonce, len(ct)))).decode("utf-8", errors="replace")
    except Exception:
        return None

def chat_room():
    if TEAM == "Offline": sim_chat(); return
    header(ic("💬") + f"CHAT EQUIPO {TEAM}", RED if TEAM == "Rojo" else CYAN)
    print(f"  {DIM}🔒 Cifrado extremo a extremo — ni el árbitro ni nadie fuera del equipo puede leer esto.{R}\n")
    for m in (api_get(f"chat?team={TEAM}") or [])[-10:]:
        texto = descifrar_chat(TEAM, m['msg']) or f"{DIM}(mensaje ilegible){R}"
        if m['player'] == PLAYER: me_card(texto)
        else: print(f"  {YELLOW}{BOLD}{ic('👤')}{m['player']}{R}\n  {DARK}▍{R}{WHITE}{texto}{R}")
    print(f"\n  {DIM}Escribe tu mensaje.{R}"); back_line()
    while True:
        msg = prompt_line("chat", "~")
        if is_back(msg): break
        api_post_auth("chat", {"msg": cifrar_chat(TEAM, msg[:200])})

def do_pvp():
    if TEAM == "Offline": print(f"\n  {GREY}Necesitas conexión al servidor.{R}"); nap(1.5); return
    header(ic("🥊") + "DESAFÍO PVP", RED)
    print(f"  {WHITE}Gastarás 50 pts de tu equipo para desafiar al rival.{R}")
    back_line(); r_ = prompt_line("pvp", "~", "¿Confirmar? (s = sí · 0 = volver)").lower()
    if r_ == 's':
        res = api_post_auth("pvp", {})
        print(f"\n  {RED}{BOLD}¡Desafío enviado!{R}" if res else f"\n  {RED}Sin puntos suficientes.{R}"); nap(2)

# ══════════════════════════════════════════════════════════════════
# INTRO
# ══════════════════════════════════════════════════════════════════
BANNER_ROWS = 6
def banner():
    """Título fijo de la aplicación (no se borra mientras corren imagen, GIF y boot)."""
    clear()
    print(f"\n  {CYAN}{BOLD}{'G R O W T H H A C K I N G   3 . 0'.center(W - 4)}{R}")
    print(f"  {CYAN}{'A C A D E M Y'.center(W - 4)}{R}")
    print(f"  {GREY}{'[ Programa de formación · Parrot OS · Laboratorio simulado ]'.center(W - 4)}{R}")
    print(f"  {DARK}{'─' * (W - 4)}{R}\n")

def fake_boot_sequence():
    logs = [f"{GREEN}[  OK  ]{R} Started Parrot OS Kernel 6.5.0.", f"{GREEN}[  OK  ]{R} Mounted /opt/academy.",
            f"{GREEN}[  OK  ]{R} Reached target Network.", f"{CYAN}[  **  ]{R} Initializing Tailscale VPN tunnel...",
            f"{GREEN}[  OK  ]{R} Tailscale connected (100.64.0.1).", f"{CYAN}[  **  ]{R} Building isolated lab 10.13.37.0/24...",
            f"{GREEN}[  OK  ]{R} Lab sandbox ready · no external traffic.", f"{GREEN}[  OK  ]{R} All services operational.",
            f"{GREEN}[  OK  ]{R} Starting GrowthHacking 3.0 Academy..."]
    for l in logs: print(f"  {l}"); nap(random.uniform(0.04, 0.12))
    nap(0.15)

def show_intro(ask_skip=False):
    global IMG_RESERVED, MR_TOP
    if ask_skip:
        o = prompt_line("intro", "~", "ENTER para ver la intro · S para omitirla")
        if o.strip().lower() in ("s", "si", "sí", "skip", "omitir", "o"):
            print(f"\n  {GREY}Intro omitida.{R}"); nap(0.3); return
    snd = play_sound("intro.wav", gain=INTRO_GAIN) or play_sound("boot.wav", gain=INTRO_GAIN)           # el sonido arranca junto al boot
    top = BANNER_ROWS + 1; IMG_RESERVED = BANNER_ROWS + 3; MR_TOP = top
    banner(); fake_boot_sequence()                      # el título se queda; solo se borra lo de abajo
    region_clear(top)
    for _ in range(4):
        print(f"  {DIM}{GREEN}{''.join(random.choice('01') for _ in range(W - 4))}{R}"); nap(0.025)
    region_clear(top)
    print_real_image("mask.jpg"); nap(0.9)             # 1) imagen, centrada y sola en su región
    region_clear(top)                                   # 2) se limpia SOLO la región: el GIF no se monta
    if not print_real_image("python-hack.gif", secs=2.2):
        region_clear(top); matrix_rain(2.5)
    print(); pause("Presiona ENTER para acceder a la terminal...")
    IMG_RESERVED = 5
    if snd and snd.poll() is None:
        try: snd.terminate()
        except Exception: pass

# ══════════════════════════════════════════════════════════════════
# INSIGNIAS
# ══════════════════════════════════════════════════════════════════
TIERS = {"bronce": (208,), "plata": (250,), "oro": (226,), "diamante": (51,)}
BADGE_BONUS = 25

def _count(fn): return sum(1 for k, v in PROFILE['scores'].items() if fn(int(k), v))
def _done(ids): return all(str(i) in PROFILE['scores'] for i in ids)
def _stat(n): return PROFILE.get('stats', {}).get(n, 0)
def _night(v): return bool(v.get('ts')) and 0 <= datetime.fromtimestamp(v['ts']).hour < 5

def build_badges():
    B = [
        ("first_step", "Primer paso", "bronce", "Completa tu primer nivel.", lambda: len(PROFILE['scores']) >= 1),
        ("perfect", "Sin errores", "bronce", "Termina un nivel sin pistas ni fallos.", lambda: _count(lambda i, v: v['hints'] == 0 and v['fails'] == 0) >= 1),
        ("perfect5", "Mente de acero", "plata", "5 niveles sin pistas ni fallos.", lambda: _count(lambda i, v: v['hints'] == 0 and v['fails'] == 0) >= 5),
        ("speed", "Rayo", "bronce", "Termina un nivel dentro del tiempo objetivo.", lambda: _count(lambda i, v: v['secs'] <= LEVEL_BY_ID[i].get('par', 90)) >= 1),
        ("speed10", "Velocista", "plata", "10 niveles dentro del tiempo objetivo.", lambda: _count(lambda i, v: v['secs'] <= LEVEL_BY_ID[i].get('par', 90)) >= 10),
        ("nohint10", "Autodidacta", "plata", "10 niveles sin usar pistas.", lambda: _count(lambda i, v: v['hints'] == 0) >= 10),
        ("night", "Búho nocturno", "bronce", "Completa un nivel de madrugada (00:00–05:00).", lambda: _count(lambda i, v: _night(v)) >= 1),
        ("ssh", "Acceso concedido", "bronce", "Entra por SSH a web01 con la clave de auditoría.", lambda: _stat('ssh') >= 1),
        ("man5", "Lector de manuales", "bronce", "Consulta 5 veces `man` dentro de un nivel.", lambda: _stat('man') >= 5),
        ("explorer", "Los tres sombreros", "plata", "Prueba los tres personajes.", lambda: len(set(PROFILE.get('chars', []))) >= 3),
        ("pts1000", "Mil puntos", "plata", "Suma 1000 puntos en niveles.", lambda: level_points() >= 1000),
        ("pts3000", "Élite", "oro", "Suma 3000 puntos en niveles.", lambda: level_points() >= 3000),
        ("path_white", "Defensor autorizado", "oro", "Completa el camino White Hat.", lambda: _done(CHARS['white']['levels'])),
        ("path_black", "Mente del atacante", "oro", "Completa el camino Black Hat.", lambda: _done(CHARS['black']['levels'])),
        ("path_gray", "Voz de la ética", "oro", "Completa el camino Gray Hat.", lambda: _done(CHARS['gray']['levels'])),
        ("final", "Examen superado", "oro", "Completa el examen final (nivel 50).", lambda: _done([50])),
        ("maquina1", "Primera máquina real", "bronce", "Resuelve tu primera máquina real del laboratorio.", lambda: len(PROFILE.get('real', {})) >= 1),
        ("maquinas5", "Domador de máquinas", "plata", "Resuelve 5 máquinas reales.", lambda: len(PROFILE.get('real', {})) >= 5),
        ("simulacro1", "Colgaste a tiempo", "bronce", "Supera tu primer simulacro de estafa (llamada o SMS).", lambda: PROFILE.get('phone', {}).get('drills_ok', 0) >= 1),
        ("antiestafa", "Anti-estafas", "plata", "Supera 5 simulacros de estafa.", lambda: PROFILE.get('phone', {}).get('drills_ok', 0) >= 5),
        ("cazador1", "Cazarrecompensas", "bronce", "Cobra tu primera recompensa.", lambda: len(PROFILE.get('bounty', {}).get('cases', {})) >= 1),
        ("cazador3", "Rastreador", "plata", "Cobra 3 recompensas.", lambda: len(PROFILE.get('bounty', {}).get('cases', {})) >= 3),
        ("espectro", "Caso ESPECTRO cerrado", "oro", "Identifica a ESPECTRO y entrega el expediente.", lambda: _adv_done("ESPECTRO")),
        ("kraken", "Caso KRAKEN cerrado", "oro", "Captura a KRAKEN (ransomware).", lambda: _adv_done("KRAKEN")),
        ("topo", "Caso TOPO cerrado", "oro", "Resuelve la amenaza interna TOPO.", lambda: _adv_done("TOPO")),
        ("aranea", "Caso ARANEA cerrado", "oro", "Desmonta el skimmer de ARANEA.", lambda: _adv_done("ARANEA")),
        ("clonador", "Caso CLONADOR cerrado", "oro", "Cierra el circuito de carding de CLONADOR.", lambda: _adv_done("CLONADOR")),
        ("bazar", "Caso BAZAR cerrado", "oro", "Entrega el expediente del mercado negro BAZAR.", lambda: _adv_done("BAZAR")),
        ("sirena", "Caso SIRENA cerrado", "oro", "Desarticula a SIRENA (SIM swap y vishing).", lambda: _adv_done("SIRENA")),
        ("cazador_todos", "Cazador total", "diamante", "Cierra todos los casos de tu camino de la Casa de Recompensas.", lambda: all(str(i) in PROFILE.get('bounty', {}).get('cases', {}) for a in BO.ADVERSARIES for i in bounty_vis_ids(a, False)) and len(PROFILE.get('bounty', {}).get('cases', {})) >= 4),
        ("course", "Leyenda de GrowthHacking 3.0", "diamante", f"Completa los {len(ORDER)} niveles.", lambda: _done(ORDER)),
    ]
    for mid in sorted(MODULES):
        ids = [l['id'] for l in LEVELS if l['module'] == mid]
        B.append((f"mod{mid}", f"Maestro del módulo {mid}", "plata", f"Completa todos los niveles de «{MODULES[mid]['name'].title()}».", lambda ids=ids: _done(ids)))
    return [dict(id=i, name=n, tier=t, desc=d, cond=c) for i, n, t, d, c in B]

BADGES = build_badges()

def show_badge_popup(b):
    col = fg(TIERS[b['tier']][0]); print(); glitch_effect()
    box(ic("🏅") + "INSIGNIA DESBLOQUEADA", [f"{col}{BOLD}{ic(BADGE_ICON.get(b['id'], ''))}{b['name']}{R}  {DIM}({b['tier']}){R}", b['desc'], f"{YELLOW}+{BADGE_BONUS} pts{R}"], col)
    play_sound("badge.wav"); vibrate(150); nap(0.7)

def check_badges():
    new = []
    for b in BADGES:
        if b['id'] in PROFILE['badges']: continue
        try: ok = b['cond']()
        except Exception: ok = False
        if ok: PROFILE['badges'][b['id']] = int(time.time()); new.append(b)
    if new:
        save_profile()
        for b in new: show_badge_popup(b); push_msg("echo", f"¡Insignia «{b['name']}»! Buen trabajo, el equipo lo celebra.")
    return new

def show_badges():
    header(ic("🏆") + "INSIGNIAS", YELLOW, f"{len(PROFILE['badges'])}/{len(BADGES)} desbloqueadas · +{BADGE_BONUS} pts cada una")
    for tier in ("diamante", "oro", "plata", "bronce"):
        col = fg(TIERS[tier][0]); items = [b for b in BADGES if b['tier'] == tier]
        if not items: continue
        print(f"  {col}{BOLD}── {tier.upper()} ──{R}")
        for b in items:
            if b['id'] in PROFILE['badges']:
                print(f"  {col}{ic(BADGE_ICON.get(b['id'], '')) or '◆ '}{b['name']}{R}  {DIM}{datetime.fromtimestamp(PROFILE['badges'][b['id']]).strftime('%d/%m %H:%M')}{R}")
                print(f"    {GREY}{b['desc']}{R}")
            else:
                print(f"  {DIM}{ic('🔒') or '◇ '}{b['name']}{R}"); print(f"    {DIM}{b['desc']}{R}")
        print()
    pause("⬅ ENTER o 0 para volver...")

# ══════════════════════════════════════════════════════════════════
# PERSONAJE Y MENÚ PRINCIPAL
# ══════════════════════════════════════════════════════════════════
def choose_character(can_back=False):
    first = True
    while True:
        header(ic("🎭") + "ELIGE TU PERSONAJE", YELLOW, "Tu personaje define tu camino y perspectiva; los demás niveles se desbloquean con [V] Ver todos.")
        if first and not eco():
            first = False
            print(f"  {DIM}{GREEN}escaneando perfiles disponibles...{R}")
            for _ in range(3):
                print(f"  {DIM}{GREEN}{''.join(random.choice('01') for _ in range(min(W - 4, 60)))}{R}", end="\r"); nap(0.06)
            print(" " * min(W, 70), end="\r")
            for k, key in enumerate(("white", "black", "gray"), 1):
                c = CHARS[key]
                cascade(lambda k=k, c=c: box(f"[{k}] " + ic(c['icon']) + c['name'], [f"{WHITE}{c['tagline']}{R}", f"{GREY}Piensa:{R} {c['think']}",
                    f"{GREY}Actúa:{R} {c['act']}", f"{GREY}Aprenderás:{R} {c['learn']}"], fg(c['color'])), 0.012)
                print()
        else:
            first = False
            for k, key in enumerate(("white", "black", "gray"), 1):
                c = CHARS[key]
                box(f"[{k}] " + ic(c['icon']) + c['name'], [f"{WHITE}{c['tagline']}{R}", f"{GREY}Piensa:{R} {c['think']}",
                    f"{GREY}Actúa:{R} {c['act']}", f"{GREY}Aprenderás:{R} {c['learn']}"], fg(c['color']))
                print()
        print(f"  {DIM}Eliges perspectiva, rango y camino recomendado (★). Después verás el menú principal; los niveles de otros caminos se ven con [V] en el panel.{R}")
        keep = PROFILE.get('char') in CHARS
        if can_back: back_line()
        elif keep: print(f"  {DIM}ENTER = seguir como {CHARS[PROFILE['char']]['short']}{R}")
        o = prompt_line("elige", "~", "personaje (1/2/3)")
        if keep and not o and not can_back: set_char(PROFILE['char']); return
        if can_back and is_back(o): return
        if o in ("1", "2", "3"):
            key = ("white", "black", "gray")[int(o) - 1]
            if not eco():
                print(); glitch_effect(); progress_bar("Sincronizando", 14, 0.5, fg(CHARS[key]['color'])); glitch_effect()
            set_char(key)
            print(); typewrite(f"Identidad activa: {CHARS[key]['name']}", 0.015, fg(CHARS[key]['color'])); nap(1.0); return

def dashboard():
    clear()
    ch = CHARS[CHAR]; cc = fg(ch['color']); pl = visible_levels(); fo = first_open()
    done = sum(1 for l in pl if str(l['id']) in PROFILE['scores']); tot = len(pl)
    tc = RED if TEAM == "Rojo" else CYAN if TEAM == "Azul" else GREY
    print(f"\n  {PURPLE}{BOLD}╔{'═' * (W - 4)}╗{R}")
    t = f'{BOLD}{WHITE}P A R R O T   A C A D E M Y{R}'
    print(f"  {PURPLE}{BOLD}║{R}{center(t, W - 4)}{' ' * max(0, (W - 4 - vlen(center(t, W - 4))))}{PURPLE}{BOLD}║{R}")
    print(f"  {PURPLE}{BOLD}╠{'═' * (W - 4)}╣{R}")
    def row(txt):
        print(f"  {PURPLE}{BOLD}║{R} {txt}{' ' * max(0, W - 5 - vlen(txt))}{PURPLE}{BOLD}║{R}")
    row(f"{ic(UI_ICON['hacker'])}{WHITE}Hacker:{R} {GREEN}{PLAYER}{R}   {ic(UI_ICON['team'])}{WHITE}Equipo:{R} {tc}{TEAM}{R}")
    row(f"{ic(ch['icon'])}{WHITE}Personaje:{R} {cc}{BOLD}{ch['short']}{R}   {ic(UI_ICON['rank'])}{WHITE}Rango:{R} {YELLOW}{rank()}{R}")
    row(f"{ic(UI_ICON['points'])}{WHITE}Puntos:{R} {YELLOW}{total_points()}{R}   {bar(done / tot, 10)} {WHITE}{done}/{tot}{R}")
    earned = [b for b in BADGES if b['id'] in PROFILE['badges']][-8:]
    row(f"{ic(UI_ICON['badges'])}{WHITE}Insignias:{R} {YELLOW}{len(PROFILE['badges'])}/{len(BADGES)}{R} " +
        (''.join(BADGE_ICON.get(b['id'], '') for b in earned) if ICONS_ON else ''.join(f"{fg(TIERS[b['tier']][0])}◆{R}" for b in earned)))
    a_ = act_now()
    row(f"{ic('📖')}{WHITE}Historia:{R} {GREEN if PROFILE.get('story') else GREY}{'ON' if PROFILE.get('story') else 'OFF'}{R} {DIM}· Acto {a_}: {acts()[a_ - 1]['title']}{R}")
    bd_ = PROFILE.get('bounty', {}); row(f"{ic('🎯')}{WHITE}Recompensas:{R} {YELLOW}{bd_.get('credits', 0)} cr{R} {DIM}· {len(bd_.get('cases', {}))}/{sum(len(bounty_vis_ids(a)) for a in BO.ADVERSARIES)} casos · {bounty_rank(bd_.get('credits', 0))}{R}")
    _ph = PROFILE.get('phone', {}); _un = sum(1 for e in _ph.get('sms', []) if not e.get('read')); _st = PROFILE.get('settings', {})
    row(f"{ic('📱')}{WHITE}Teléfono:{R} {YELLOW}{_un} SMS sin leer{R} {DIM}· 🎙 {sum(1 for e in _ph.get('vm', []) if not e['read'])} buzón · {'🔊' if _st.get('sound', True) else '🔇'} {'📳' if _st.get('vibrate', True) else '📴'} · simulacros {_ph.get('drills_ok', 0)}/{_ph.get('drills', 0)}{R}")
    if unread(): row(f"{ic('📨')}{YELLOW}{BOLD}{unread()} mensaje(s) nuevo(s) del equipo{R} {DIM}→ [C]{R}")
    print(f"  {PURPLE}{BOLD}╚{'═' * (W - 4)}╝{R}\n")
    mine = set(my_path())
    mod_order = []
    for l in pl:
        if l['module'] not in mod_order: mod_order.append(l['module'])
    for mid in mod_order:
        lv = [l for l in pl if l['module'] == mid]; m = MODULES[mid]
        d = sum(1 for l in lv if str(l['id']) in PROFILE['scores'])
        print(f"  {fg(m['color'])}{BOLD}▌ {ic(MODULE_ICON.get(mid, ''))}{m['name']}{R}  {bar(d / len(lv), 6, fg(m['color']))}")
        for l in lv:
            kk = f"{l['id']:02d}"; s_ = PROFILE['scores'].get(str(l['id'])); star = f"{cc}★{R}" if l['id'] in mine else " "
            li = ic(LEVEL_ICON.get(l['id'], ''))
            mk_done, mk_next, mk_open = (UI_ICON['done'], UI_ICON['next'], "  ") if ICONS_ON else ("✓", "▶", "○")
            locked = level_locked(l['id'])
            if s_: print(f"   {star}{GREEN}{mk_done}{R} {li}[{kk}] {GREY}{l['title']}{R} {DIM}({s_['pts']} pts){R}")
            elif l['id'] == fo: print(f"   {star}{YELLOW}{mk_next}{R} {li}[{kk}] {WHITE}{BOLD}{l['title']}{R}")
            elif locked: print(f"   {star}{DIM}🔒{R} {li}[{kk}] {DIM}{l['title']}{R}")
            else: print(f"   {star}{WHITE}{mk_open}{R} {li}[{kk}] {WHITE}{l['title']}{R}")
        print()
    print(f"  {DARK}{'─' * (W - 4)}{R}")
    vis = f"viendo TODOS los niveles ({len(pl)})" if SHOW_ALL else f"viendo solo tu camino {ch['short']} ({len(pl)} de {len(ORDER)})"
    print(f"  {DIM}{cc}★{R}{DIM} tu camino · ▶ siguiente recomendado · {vis}{R}")
    print(f"  {DIM}[Nº] Jugar nivel · {ic('🔓')}[V] {'Solo mi camino' if SHOW_ALL else 'Ver todos los niveles'}{R}")
    back_line(f" {DIM}al menú principal{R}")

# ═════════ MENÚ PRINCIPAL (después de elegir personaje) ═════════
def lupa_view(text, title="LUPA"):
    """Muestra un texto en letras GRANDES, por páginas. ENTER = siguiente · 0 = salir."""
    if _falta("la lupa", "bigfont.py"): return
    ls = BF.wrap("".join(c for c in BF.clean(text) if c in BF.G), W - 6)
    per = max(1, (shutil.get_terminal_size().lines - 9) // 4); pages = [ls[i:i + per] for i in range(0, len(ls), per)] or [[""]]
    for n, pg in enumerate(pages, 1):
        clear(); print(f"\n  {CYAN}{BOLD}🔍 {title}{R}  {DIM}{n}/{len(pages)}{R}\n")
        for l in pg:
            for row in BF.render(l, WHITE + BOLD, R): print(f"   {row}")
            print()
        o = prompt_line("lupa", "~", "ENTER = siguiente · 0 = salir" if n < len(pages) else "ENTER = cerrar")
        if o.strip() in ("0", "q", "salir") : return

def lupa_screen():
    """Tamaño del texto: lupa, letra grande en títulos y guía para el zoom real de Termux (que reajusta el juego solo)."""
    while True:
        refresh_size(); sz = shutil.get_terminal_size()
        header(ic("🔍") + "LUPA Y TAMAÑO DE LETRA", CYAN, "Para todo el texto: zoom de la terminal. Para leer un fragmento: lupa.")
        ok = "Cómodo" if sz.columns <= 50 else "Pequeño: acerca el zoom" if sz.columns >= 70 else "Normal"
        box(ic("📐") + "TU PANTALLA", [f"{WHITE}{sz.columns} columnas × {sz.lines} filas{R}  {DIM}→ {ok}{R}",
            f"{GREY}Menos columnas = letras más grandes. Con 40-45 se lee muy bien en un móvil.{R}"], CYAN)
        print(f"  {YELLOW}1{R} {WHITE}Lupa: escribir un texto y verlo enorme{R}\n  {YELLOW}2{R} {WHITE}Títulos en letras grandes: {GREEN + 'ACTIVADOS' + R if _cfg('big', False) else RED + 'desactivados' + R}{R}\n"
              f"  {YELLOW}3{R} {WHITE}Cómo agrandar TODO el texto (zoom de Termux){R}\n  {YELLOW}4{R} {WHITE}Vista previa{R}")
        back_line(); o = prompt_line("lupa", "~", "opción").lower()
        if is_back(o): return
        if o == "1":
            t = prompt_line("lupa", "~", "texto a ampliar")
            if t: lupa_view(t, "LUPA")
        elif o == "2": _settings()['big'] = not _cfg('big', False); save_profile()
        elif o == "3":
            clear(); print(); box(ic("📱") + "ZOOM DE TODA LA TERMINAL", [
                f"{YELLOW}1.{R} {WHITE}Pellizca con dos dedos sobre la pantalla de Termux: se agranda o se encoge la letra.{R}",
                f"{YELLOW}2.{R} {WHITE}El juego detecta el nuevo tamaño y se redibuja solo al pulsar ENTER.{R}",
                f"{YELLOW}3.{R} {WHITE}Gira el móvil a vertical para más altura, o a horizontal para más anchura.{R}",
                f"{GREY}Con letra muy grande usa el comando `lupa` o los títulos grandes para ver menos y mejor.{R}"], CYAN); pause()
        elif o == "4":
            clear(); print(); big_print("NIVEL 07", GREEN + BOLD, 3); big_print("Hola recluta", WHITE + BOLD, 3); pause()

def generate_all_voices():
    """Pre-genera con ElevenLabs todas las llamadas (y sus mensajes de voz del buzón); los mensajes de texto no llevan voz (caché en voz/el/), para que suenen al instante y sin gastar de nuevo."""
    if not EL.get_key(): print(f"\n  {RED}✗ Pon primero tu clave de ElevenLabs (opción 1).{R}"); pause(); return
    items = []
    calls = list(PH.CALL_BY_ID.values()) + [PH.padrino_call(k, CHAR, 0, i) for k, v in PH.PADRINO_LINES.items() for i in range(len(v))]
    for c in calls:
        c = _con_sun(c); vp = c.get('voice', c['id'])
        for st in c['steps']:
            raw = st.get('say')
            if not raw: continue
            fx_ = EL.fx_for(vp)
            items.append((_T(raw), vp, fx_))
            if "{" in raw:                           # cada trozo FIJO suelto también: así se recicla entre todos los jugadores, no solo para tu nombre
                items += [(seg, vp, fx_) for seg in EL.split_template(raw) if not (seg.startswith("{") and seg.endswith("}"))]
    for m in ("nyx", "byte", "echo"):                          # reacciones fijas del equipo (voz por radio)
        for pool in (ST.GOOD_M, ST.OK_M, ST.ROUGH_M):
            for tx in pool[m]: items.append((_T(tx) + " Cambio.", m, "radio"))
    seen_p = set(); uniq = []
    for it in items:
        cp = EL.cache_path(it[0], it[1], it[2])[0]
        if cp not in seen_p: seen_p.add(cp); uniq.append(it)
    items = uniq
    pend = [(t, v, f) for t, v, f in items if not os.path.exists(EL.cache_path(t, v, f)[0])]
    chars = sum(len(EL._clip(t)) for t, _, _ in pend); left = EL.remaining()
    box(ic("🎙") + "GENERAR VOCES DE LLAMADAS Y MENSAJES DE VOZ", [f"{WHITE}{len(items)} líneas en total · {GREEN}{len(items) - len(pend)} ya generadas{R}{WHITE} · {YELLOW}{len(pend)} por generar (~{chars:,} caracteres){R}",
        f"{GREY}Créditos disponibles: {left:,}{R}" if left is not None else f"{GREY}Créditos: no se pudo consultar{R}", f"{GREY}Ctrl+C para detener; lo ya generado se queda guardado.{R}"], CYAN)
    if not pend: pause(); return
    if left is not None and chars > left: print(f"  {YELLOW}⚠ No alcanzan los créditos para todo; se generará hasta donde lleguen.{R}")
    if prompt_line("voces", "~", "¿generar ahora? (s/n)").lower() not in ("s", "si", "sí", "y"): return
    ok = 0
    try:
        for k, (t, v, f) in enumerate(pend, 1):
            sys.stdout.write(f"\r{' ' * (MARGIN + 2)}{CYAN}{'▰' * (20 * k // len(pend))}{DARK}{'▱' * (20 - 20 * k // len(pend))}{R} {k}/{len(pend)}  {GREEN}✓ {ok}{R}   "); sys.stdout.flush()
            if EL.get_wav(t, v, f): ok += 1
            elif EL.LAST_ERR.get("msg") and "créditos" in EL.LAST_ERR["msg"] + "": break
    except KeyboardInterrupt: pass
    print(f"\n\n  {GREEN}✔ {ok} voces generadas.{R}" + (f" {YELLOW}Último error: {EL.LAST_ERR['msg']}{R}" if EL.LAST_ERR.get("msg") and ok < len(pend) else "")); pause()

def elegir_voz_padrino():
    """Elige la voz de hombre del Padrino entre las de TU cuenta de ElevenLabs y la prueba al momento."""
    if not EL.get_key(): print(f"\n  {RED}✗ Pon primero tu clave de ElevenLabs (opción 1).{R}"); pause(); return
    vs = EL.list_voices()[:12]
    if not vs: print(f"\n  {RED}✗ No pude leer las voces de tu cuenta.{R}"); pause(); return
    box(ic("🎩") + "VOZ DEL PADRINO", [f"{YELLOW}{k}{R} {WHITE}{n}{R} {DIM}{'♂ hombre' if g == 'male' else '♀ mujer' if g == 'female' else g}{R}" for k, (_, n, g) in enumerate(vs, 1)] +
        ["", f"{DIM}En plan gratis solo funcionan algunas. Si falla, prueba otra o crea/clona una voz de hombre en tu cuenta.{R}"], PURPLE)
    o = prompt_line("padrino", "~", "número · ENTER = volver")
    if not o.isdigit() or not (1 <= int(o) <= len(vs)): return
    vid = vs[int(o) - 1][0]; EL.set_voice("padrino", vid)
    p = EL.get_wav("Buenas tardes. Le habla El Padrino. Será un honor acompañarle en su camino.", "padrino", "phone")
    if p: print(f"  {GREEN}🔊 Probando la voz…{R}"); wait_voice(play_path(p), 15)
    else: print(f"  {RED}✗ {EL.LAST_ERR.get('msg') or 'esa voz no funciona en tu plan'}{R}")
    pause()

def audio_library():
    """Biblioteca de audios guardados: cuántos hay, cuánto ocupan y copia a Descargas para respaldarlos."""
    n, b = EL.library(); sd = os.path.expanduser("~/storage/downloads")
    box(ic("🎞") + "BIBLIOTECA DE AUDIOS", [f"{WHITE}{n} audios guardados · {b / 1e6:.1f} MB{R}", f"{GREY}Carpeta: {EL.CACHE}{R}",
        f"{GREY}Se reutilizan siempre: no gastan créditos ni necesitan internet ni clave.{R}", f"{GREY}Índice legible: indice.json (qué dice cada audio).{R}"], CYAN)
    if not n: pause(); return
    o = prompt_line("audios", "~", "C = copiar a Descargas (respaldo) · ENTER = volver").lower()
    if o == "c":
        dst = os.path.join(sd if os.path.isdir(sd) else RT.WEB, "GrowthHacking3_Audios"); os.makedirs(dst, exist_ok=True); k = 0
        for f in os.listdir(EL.CACHE):
            if f.endswith((".wav", ".json")):
                try: shutil.copy2(os.path.join(EL.CACHE, f), os.path.join(dst, f)); k += 1
                except Exception: pass
        print(f"  {GREEN}✔ {k} archivos copiados a {dst}{R}"); print(f"  {GREY}Para restaurarlos en otro móvil, copia esos .wav a {EL.CACHE}{R}"); pause()

def _tg_key():
    try:
        import padrino_bot as PB; return PB.get_token()
    except Exception: return ""

def _tg_save(k):
    import padrino_bot as PB; PB.save_token(k)

def cve_library():
    """Biblioteca CVE segmentada: cada ficha se desbloquea al resolver el nivel relacionado."""
    if _falta("la biblioteca CVE", "cve.py"): pause(); return
    while True:
        sc = PROFILE['scores']; fich, un = CV.estado(sc)
        header(ic("📚") + "BIBLIOTECA CVE", fg(81), f"{len(un)}/{len(fich)} fichas desbloqueadas · se abren al resolver los niveles relacionados · CVSS aproximado")
        for i, (k, icn, nom) in enumerate(CV.SEGMENTOS, 1):
            tot = [f for f in fich if f['seg'] == k]; ok = [f for f in tot if CV.desbloqueada(f, sc)]
            print(f"  {YELLOW}{i}{R} {icn} {WHITE}{nom}{R}  {bar(len(ok) / max(1, len(tot)), 10, GREEN)} {DIM}{len(ok)}/{len(tot)}{R}")
        back_line(); o = prompt_line("cve", "~", "segmento")
        if is_back(o): return
        if not o.isdigit() or not (1 <= int(o) <= len(CV.SEGMENTOS)): continue
        k, icn, nom = CV.SEGMENTOS[int(o) - 1]
        while True:
            fs = [f for f in CV.FICHAS if f['seg'] == k]
            header(icn + " " + nom.upper(), fg(81), "elige una ficha")
            for j, f in enumerate(fs, 1):
                if CV.desbloqueada(f, sc): print(f"  {YELLOW}{j}{R} {GREEN}🔓{R} {WHITE}{f['id']}{R} {DIM}· {f['nombre']}{R}")
                else:
                    n0 = f['niveles'][0]; print(f"  {GREY}{j} 🔒 ???  · resuelve el nivel {n0}: {LEVEL_BY_ID[n0]['title'] if n0 in LEVEL_BY_ID else ''}{R}")
            back_line(); o2 = prompt_line("cve", "~", "ficha")
            if is_back(o2): break
            if not o2.isdigit() or not (1 <= int(o2) <= len(fs)): continue
            f = fs[int(o2) - 1]
            if not CV.desbloqueada(f, sc): print(f"\n  {YELLOW}🔒 Bloqueada: resuelve el nivel {f['niveles'][0]} para abrirla.{R}"); nap(1.2); continue
            header(ic("📚") + f["id"], fg(81), f["nombre"])
            box("FICHA", [f"{WHITE}Afecta:{R} {f['afecta']}", f"{WHITE}Gravedad (CVSS aprox.):{R} {YELLOW}{f['cvss']}{R}", "",
                          f"{WHITE}¿Qué es?{R} {f['que']}", "", f"{WHITE}Cómo se corrige:{R} {f['fix']}", "", f"{GREEN}Lección:{R} {f['leccion']}"], fg(81))
            fuente = "cwe.mitre.org (catálogo de debilidades, MITRE)" if f["id"].startswith("CWE-") else "nvd.nist.gov"
            print(f"  {DIM}Fuente oficial: busca el ID en {fuente}. Uso solo defensivo y educativo.{R}"); pause()

def cve_aviso():
    """Tras un nivel: avisa de las fichas CVE recién desbloqueadas."""
    if not CV or not hasattr(CV, "estado"): return
    seen = PROFILE.setdefault('cve_seen', []); _, un = CV.estado(PROFILE['scores'])
    nuevas = [f for f in un if f['id'] not in seen]
    if not nuevas: return
    for f in nuevas: seen.append(f['id'])
    box(ic("📚") + "NUEVA FICHA EN LA BIBLIOTECA CVE", [f"{GREEN}🔓{R} {WHITE}{f['id']}{R} {DIM}· {f['nombre']}{R}" for f in nuevas[:4]] + [f"{GREY}Ábrela con la opción 16 (o tecla V) del menú.{R}"], fg(81))
    save_profile()

def keys_screen():
    """Claves de ElevenLabs (voz realista y radio) y Groq (IA real). Se guardan solo en este dispositivo."""
    if _falta("las claves de voz e IA", "eleven.py") or _falta("las claves de voz e IA", "groq_ai.py"): pause(); return
    while True:
        us = EL.usage(True) if EL.get_key() else None
        st_el = (f"{GREEN}✓ conectada{R}" + (f" {DIM}· {us[0]:,}/{us[1]:,} caracteres este mes{R}" if us else "")) if EL.get_key() else f"{RED}✗ sin clave{R}"
        st_gq = f"{GREEN}✓ conectada{R}" if GQ.get_key() else f"{RED}✗ sin clave{R}"
        header(ic("🔑") + "CLAVES DE VOZ E IA", YELLOW, "Se guardan en este dispositivo (permisos 600). Nunca las pegues en un chat.")
        box(ic("🎙") + "ESTADO", [f"{WHITE}ElevenLabs{R} (voz realista y radio)  {st_el}", f"{WHITE}Groq{R} (IA real en el módulo IA)       {st_gq}", f"{WHITE}OpenRouter{R} (respaldo si falla Groq)  {GREEN + '✓ conectada' + R if GQ.or_get_key() else RED + '✗ sin clave' + R}",
            f"{WHITE}Telegram{R} (bot @ElPadrinoGrowth_bot)     {GREEN + '✓ token guardado' + R if _tg_key() else RED + '✗ sin token' + R}",
            f"{WHITE}Voz IA{R} {GREEN + 'ACTIVADA' + R if _cfg('el') else RED + 'DESACTIVADA' + R}  {DIM}(si falla o se acaban los créditos, usa la voz del móvil){R}"], CYAN)
        print(f"  {YELLOW}1{R} {WHITE}Poner / cambiar clave de ElevenLabs{R}\n  {YELLOW}2{R} {WHITE}Poner / cambiar clave de Groq{R}\n  {YELLOW}3{R} {WHITE}Activar / desactivar voz IA{R}\n  {YELLOW}4{R} {WHITE}Probar voz de radio{R}\n  {YELLOW}5{R} {WHITE}Generar TODAS las voces de llamadas y mensajes de voz{R} {DIM}(una vez; luego suenan al instante){R}\n  {YELLOW}8{R} {WHITE}Poner / cambiar clave de OpenRouter (respaldo de IA){R}\n  {YELLOW}9{R} {WHITE}Poner / cambiar token del bot de Telegram{R}\n  {YELLOW}7{R} {WHITE}Elegir la voz de hombre del Padrino{R}\n  {YELLOW}6{R} {WHITE}Biblioteca de audios guardados{R} {DIM}({EL.library()[0]} · respaldo en Descargas){R}")
        back_line(); o = prompt_line("claves", "~", "opción").lower()
        if is_back(o): return
        if o in ("1", "2", "8", "9"):
            print(f"\n  {WHITE}Pega la clave (no se ve al escribir):{R}")
            try: k = getpass.getpass("  clave › ").strip()
            except Exception: k = ""
            if k:
                {"1": EL.save_key, "2": GQ.save_key, "8": GQ.or_save_key, "9": _tg_save}[o](k); print(f"  {GREEN}✓ Guardada.{R}"); nap(0.8)
        elif o == "3": _settings()['el'] = not _cfg('el'); save_profile()
        elif o == "5": generate_all_voices()
        elif o == "6": audio_library()
        elif o == "7": elegir_voz_padrino()
        elif o == "4":
            p = EL.get_wav("Base a recluta, ¿me recibe? Cambio. Aquí SOMBRA, fuerte y claro. Fuera.", "nyx", "radio") if EL.get_key() else None
            if p: print(f"  {GREEN}🔊 Reproduciendo…{R}"); wait_voice(play_path(p), 15)
            else: print(f"  {RED}✗ {EL.LAST_ERR['msg'] or 'Pon primero tu clave de ElevenLabs'}.{R}"); pause()

def eco(): return bool(_cfg('eco', True))

def cascade(fn, delay=0.03):
    """Dibuja lo que imprime fn() línea a línea (animación de entrada)."""
    if SPEED == 0 or eco(): fn(); return
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): fn()
    for ln in buf.getvalue().splitlines(): sys.stdout.write(ln + "\n"); sys.stdout.flush(); nap(delay)

def transition(text="Abriendo"):
    """Barrido corto al cambiar de pantalla."""
    if SPEED == 0 or eco(): return
    n = max(8, min(30, W - 16))
    for i in range(n + 1):
        sys.stdout.write(f"\r{' ' * (MARGIN + 2)}{CYAN}{'▰' * i}{DARK}{'▱' * (n - i)}{R}"); sys.stdout.flush(); nap(0.012)
    sys.stdout.write("\r" + " " * (W + MARGIN) + "\r")

_SESS = {"padrino": False}
def main_menu():
    """Hub: modo historia, casa de recompensas, teléfono… y el panel de niveles."""
    global SHOW_ALL
    planet_auto()
    if not _SESS["padrino"]:                                    # al volver tras un día o más, El Padrino te saluda
        _SESS["padrino"] = True; ls_ = PROFILE.get('last_seen', 0); PROFILE['last_seen'] = int(time.time()); save_profile()
        if ls_ and time.time() - ls_ > 20 * 3600 and PROFILE.get('story'): padrino_event("vuelta", int(time.time() // 86400))
    while True:
        if SERVER_URL: api_post_auth("heartbeat", {})
        check_badges(); ch = CHARS[CHAR]; _un = sum(1 for e in _phone().get('sms', []) if not e.get('read')); mu = unread()
        _on = online_now(); header(ic("🏠") + "MENÚ PRINCIPAL", PURPLE, f"{PLAYER} · {ch['short']} · {rank()} · {total_points()} pts" + (f" · 👥 {_on['online']} en línea" if _on else ""))
        items = [("1", "📖", "Modo historia", f"{'ON' if PROFILE.get('story') else 'OFF'} · actos y misiones"),
                 ("2", "🎯", "Casa de recompensas", f"{PROFILE.get('bounty', {}).get('credits', 0)} cr · cazar adversarios"),
                 ("3", "📱", "Teléfono", f"{_un} SMS sin leer · llamadas · ajustes"),
                 ("4", "💬", "Chat del equipo", f"{mu} nuevo(s)" if mu else "mensajes y ayuda"),
                 ("5", "🏆", "Equipos / marcador", ""), ("6", "🥊", "PvP", "desafío entre equipos"),
                 ("7", "⚙", "Enviar flag real", "máquinas reales"), ("8", "📈", "Gráficas", "tu evolución"),
                 ("9", "🏅", "Insignias", f"{len(PROFILE['badges'])}/{len(BADGES)}"), ("10", "🎭", "Cambiar personaje", ""),
                 ("11", "🎬", "Ver intro", ""), ("12", "🔊", "Volumen", "subir / bajar"),
                 ("13", "🎓", "▶ PANEL DE NIVELES", f"tu camino {ch['short']} · jugar y progresar"),
                 ("14", "📜", "Perfil y constancias", "por tema y ruta · PDF · tu logo"),
                 ("15", "🧠", "Cerebro de aprendizaje", "métricas + red neuronal · HTML"),
                 ("16", "📚", "Biblioteca CVE", "fichas por tema · se desbloquean jugando"),
                 ("17", "🛰", "Nodos Tailscale", "guardados · activo / inactivo"),
                 ("18", "🧪", "Máquinas de práctica libre", "legales y gratuitas"),
                 ("19", "🧭", "Dashboard (todo en uno)", "mapa + perfil + aprendizaje + comunidad · HTML"),
                 ("20", "🧩", "Niveles de la comunidad", "creados por tu árbitro · requiere estar conectado")]
        lines = [f"{YELLOW}{k:>2}{R} {ic(i)}{WHITE}{BOLD}{n}{R}" + (f"  {DIM}{d}{R}" if d else "") for k, i, n, d in items]
        cascade(lambda: box(ic("🧭") + "¿QUÉ QUIERES HACER?", lines, PURPLE), 0.03)
        print(f"  {YELLOW} E{R} {WHITE}🔋 Modo ahorro:{R} {GREEN + 'ON' + R if eco() else RED + 'OFF' + R} {DIM}(sin animaciones decorativas){R}")
        print(f"  {YELLOW} K{R} {WHITE}🔑 Claves de voz e IA{R} {DIM}({'voz IA ✓' if EL.get_key() else 'sin clave'}){R}   {YELLOW}W{R} {WHITE}🌍 Planeta{R}   {YELLOW}Y{R} {WHITE}🧠 Cerebro{R}   {YELLOW}D{R} {WHITE}📜 Constancias{R}   {YELLOW}Z{R} {WHITE}🔍 Lupa{R}   {YELLOW}0{R} {WHITE}🚪 Salir del juego{R}\n")
        if _events_on() and PROFILE.get('story') and random.random() < 0.12: random_event()
        o = prompt_line("menú", "~", "opción").lower()
        if o in ("0", "q", "exit", "salir"): return
        if o in ("x",): o = "10"
        if o == "e": _settings()['eco'] = not eco(); save_profile(); continue
        act = {"13": levels_panel, "1": show_story, "2": bounty_menu, "3": phone_menu, "4": chat_room, "5": show_teams, "6": do_pvp,
               "7": submit_real_flag, "8": show_charts, "9": show_badges, "10": lambda: choose_character(True), "11": show_intro, "12": volume_screen, "14": perfil_html, "d": perfil_html, "15": cerebro_html, "y": cerebro_html, "16": cve_library, "v": cve_library, "17": tailscale_screen, "s": tailscale_screen, "18": practica_screen, "u": practica_screen, "19": dashboard_html, "j": dashboard_html, "20": comunidad_niveles, "o": comunidad_niveles,
               "h": show_story, "r": bounty_menu, "l": phone_menu, "c": chat_room, "m": chat_room, "t": show_teams, "p": do_pvp,
               "k": keys_screen, "z": lupa_screen, "w": planet_html, "f": submit_real_flag, "g": show_charts, "b": show_badges, "i": show_intro, "n": levels_panel}.get(o)
        if act: transition(); act()
        elif o.isdigit() and int(o) in LEVEL_BY_ID: transition(); levels_panel(int(o))

def levels_panel(first=None, once=False):
    """Panel con los niveles. [0] vuelve al menú principal. once=True: juega solo la misión `first` y vuelve."""
    global SHOW_ALL
    pending = first
    while True:
        if once and pending is None: return
        if SERVER_URL: api_post_auth("heartbeat", {})
        check_badges()
        if pending is None:
            dashboard(); opt = prompt_line("niveles", "~").lower()
        else: opt, pending = str(pending), None
        if is_back(opt): return
        if opt == 'v': SHOW_ALL = not SHOW_ALL; continue
        try: lid = int(opt)
        except ValueError: continue
        if lid not in LEVEL_BY_ID: continue
        if level_locked(lid):
            if lid == BONUS_EPILOGO:
                print(f"\n  {YELLOW}🔒 Nivel secreto: termina los tres caminos (todo el curso) para desbloquear este epílogo.{R}")
            else:
                fo_ = first_open()
                if fo_ and fo_ in my_path():
                    print(f"\n  {YELLOW}🔒 Nivel bloqueado: con Modo Historia activo, termina antes el nivel {fo_:02d} ({LEVEL_BY_ID[fo_]['title']}) para que se desbloquee.{R}")
                else: print(f"\n  {YELLOW}🔒 Nivel bloqueado: avanza por tu camino en orden para desbloquearlo.{R}")
            nap(1.4); continue
        if not SHOW_ALL and lid not in my_path():
            print(f"\n  {DIM}Ese nivel es de otro camino (sin historia, pero puedes jugarlo).{R}"); nap(1.0)
        try: story_before(LEVEL_BY_ID[lid])
        except KeyboardInterrupt: print()
        except Exception: log_event("story_before")
        try: res = play_level(LEVEL_BY_ID[lid])
        except KeyboardInterrupt: log_event("Ctrl+C dentro del nivel"); print(f"\n  {ORANGE}Nivel interrumpido; vuelves al panel.{R}"); nap(1); continue
        except Exception:
            log_event("play_level"); print(f"\n  {RED}⚠ Error en el nivel; vuelves al panel (detalle en error_log.txt).{R}"); nap(2); continue
        if res:
            old = PROFILE['scores'].get(str(lid))
            if not old or res['pts'] >= old['pts']: PROFILE['scores'][str(lid)] = res
            try: save_profile()
            except Exception: log_event("save_profile")
            for fn, args in ((check_badges, ()), (cve_aviso, ()), (story_after, (LEVEL_BY_ID[lid], res)), (random_event, ())):   # cada paso protegido: nada de lo posterior al nivel cierra el juego
                try: fn(*args)
                except KeyboardInterrupt: _CALL["on"] = False; stop_voice(); print()
                except Exception: log_event(f"post-nivel {fn.__name__}")
            print(f"\n  {GREEN}» Actualizando base de datos local...{R}"); nap(0.4)
            done_ids = {int(k) for k in PROFILE['scores']}
            if set(ORDER) <= done_ids:
                print(); box(ic("🎓") + "¡CURSO COMPLETO!", [f"{YELLOW}{BOLD}Completaste los tres caminos.{R}",
                    f"Puntos: {total_points()} · Rango: {rank()}"], YELLOW)
                seen_g = PROFILE.setdefault('story_seen', [])
                if "graduacion" not in seen_g:
                    seen_g.append("graduacion"); save_profile()
                    padrino_event("graduacion")
                    print(); box(ic("🧠") + "NIVEL SECRETO DESBLOQUEADO", [
                        f"{YELLOW}{BOLD}Nivel {BONUS_EPILOGO} · {LEVEL_BY_ID[BONUS_EPILOGO]['title']}{R}",
                        "IA local y RAG en Termux, sin internet. Escríbelo en el panel de niveles."], CYAN)
            elif set(my_path()) <= done_ids and lid in my_path():
                print(); box(ic("🏁") + "¡CAMINO COMPLETADO!", [f"{YELLOW}{BOLD}Terminaste el camino {CHARS[CHAR]['short']}.{R}",
                    "Cambia de personaje desde el menú principal y mira el mismo mundo con otros ojos."], YELLOW)
            pause("ENTER para regresar al panel...")

def enable_volume_keys():
    """Termux por defecto usa los botones de volumen como Ctrl/teclas especiales (y Ctrl+C cierra el juego).
    Con volume-keys=volume los botones suben/bajan el volumen del sistema mientras juegas."""
    if not (shutil.which("termux-reload-settings") or os.path.isdir(os.path.expanduser("~/.termux"))): return
    try:
        d = os.path.expanduser("~/.termux"); os.makedirs(d, exist_ok=True)
        f = os.path.join(d, "termux.properties")
        lines = open(f, encoding="utf-8").read().splitlines() if os.path.exists(f) else []
        if any(re.match(r"\s*volume-keys\s*=\s*volume\b", l) for l in lines): return
        lines = [l for l in lines if not re.match(r"\s*volume-keys\s*=", l)]
        lines.append("volume-keys = volume")
        open(f, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        subprocess.run(["termux-reload-settings"], timeout=8)
        print(f"  {GREEN}🔊 Botones de volumen activados:{R} {GREY}ahora suben/bajan el volumen mientras juegas.{R}"); nap(1.5)
    except Exception: log_event("enable_volume_keys")

def main():
    global PLAYER, SERVER_URL, TOKEN, TEAM, SAVE_PATH, SHOW_ALL, ULTIMO_JUGADOR_PATH
    if FALTAN:
        print(f"\n  {YELLOW}⚠ Faltan archivos opcionales: {', '.join(FALTAN)}{R}\n  {GREY}El juego funciona, pero esas funciones (mapa, IA, audio, voz) no estarán hasta que los copies a la carpeta.{R}")
        for mod, why in FALTAN_WHY.items(): print(f"  {GREY}· {mod}: {why} {DIM}(si el archivo SÍ está en la carpeta, revisa el nombre exacto y borra __pycache__){R}")
        nap(2)
    clear(); print(f"\n  {CYAN}{BOLD}INICIANDO TERMINAL SEGURA...{R}\n")
    ULTIMO_JUGADOR_PATH = os.path.join(RT.DATOS, "ultimo_jugador.txt")
    ultimo = leer_ultimo_jugador()
    while True:
        etiqueta = f"Nombre de hacker (ENTER = {ultimo})" if ultimo else "Nombre de hacker (obligatorio)"
        cruda = prompt_line("login", "~", etiqueta)
        if not cruda and ultimo: PLAYER = ultimo; break
        PLAYER = re.sub(r"[^\w .-]", "", cruda, flags=re.UNICODE).strip()[:24]
        if PLAYER and PLAYER.lower() != "exit": break
        pista = f" {GREY}(o ENTER para seguir como {ultimo}){R}" if ultimo else ""
        print(f"  {RED}✗ El nombre no puede estar vacío.{R} {GREY}Elige un alias para tu perfil y tu equipo.{R}{pista}")
    guardar_ultimo_jugador(PLAYER)
    enable_volume_keys()
    connect_server()
    SAVE_PATH = ruta_guardado(PLAYER)
    load_profile(); PH.ensure_sounds(RT.SFX)
    try: os.makedirs(VOICE_DIR, exist_ok=True)
    except Exception: pass
    if MOVIDOS: print(f"\n  {GREEN}📁 Se ordenaron {MOVIDOS} archivo(s) en carpetas{R} {DIM}(imágenes, audio, usuarios, datos, claves, registros). Mira LEEME_CARPETAS.txt{R}"); time.sleep(1.2)
    if not PROFILE.get('keys_asked'):                     # una sola vez por perfil, al principio de todo
        PROFILE['keys_asked'] = True; save_profile()
        if not (EL.get_key() or GQ.get_key() or GQ.or_get_key()):    # si YA hay alguna clave puesta, ni se pregunta
            print(); box(ic("🔑") + "VOZ REAL E IA, DESDE EL PRINCIPIO", [
                f"{WHITE}GrowthHacking 3.0 Academy suena mejor con voz real (ElevenLabs) y trae un laboratorio de IA real (Groq, módulo 17).{R}",
                f"{GREY}Ambas claves son gratis: elevenlabs.io · console.groq.com/keys.{R}",
                f"{GREY}Si prefieres, sáltalo y ponlas luego desde el menú → Claves de voz e IA.{R}"], CYAN)
            o_k = prompt_line("claves", "~", "¿Ingresarlas ahora? (s/n)").strip().lower()
            if o_k and o_k[0] == "s": keys_screen()
    show_intro(ask_skip=True)          # imagen + GIF + sonido al arrancar el programa · se puede omitir con S
    choose_character()                # 1) personaje (ENTER conserva el guardado)
    while True:                       # 2) menú principal → 3) panel de niveles; un error no cierra el juego
        try: main_menu(); break
        except KeyboardInterrupt:
            log_event("Ctrl+C en el menú"); _CALL["on"] = False; stop_voice()
            print(f"\n  {ORANGE}Ctrl+C: vuelves al menú. Púlsalo otra vez para salir del juego.{R}"); nap(0.8)
        except SystemExit: raise
        except Exception as e:
            log_event(f"Error en el menú: {type(e).__name__}: {e}")
            print(f"\n  {RED}⚠ Ocurrió un error ({type(e).__name__}: {str(e)[:60]}). Volviendo al menú. Detalle en error_log.txt{R}"); nap(2)
    show_outro()


def show_outro():
    """Al salir con q / exit: GIF «academy» y resumen."""
    global IMG_RESERVED
    IMG_RESERVED = BANNER_ROWS + 5; banner()
    print_real_image("academy .gif", secs=3.5)
    print(); print(f"  {ic('👋')}{GREEN}{BOLD}Sesión finalizada.{R}  {GREY}Puntos: {total_points()} · Insignias: {len(PROFILE.get('badges', {}))}/{len(BADGES)}{R}")
    print(f"  {DIM}Hackea para proteger. Nos vemos pronto, {PLAYER}.{R}\n")


RUN_FLAG = os.path.join(RT.LOGS, ".sesion_activa")

def _arranque_seguro():
    """Wake-lock de Termux y detección de cierres bruscos (señal 9 = Android mató el proceso, no es un fallo del juego)."""
    brusco = os.path.exists(RUN_FLAG)
    try: open(RUN_FLAG, "w").write(str(os.getpid()))
    except Exception: pass
    if shutil.which("termux-wake-unlock"): subprocess.Popen(["termux-wake-unlock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # libera cualquier wake-lock olvidado (gasta batería)
    if brusco and os.path.exists('/data/data/com.termux'):
        print(); box(ic("⚠") + "LA SESIÓN ANTERIOR SE CERRÓ DE GOLPE", [
            f"{WHITE}«signal 9» = Android cerró Termux por ahorro de batería o por demasiados procesos.{R}",
            f"{YELLOW}1.{R} {WHITE}Ajustes de Android → Apps → Termux → Batería → «Sin restricciones».{R}",
            f"{YELLOW}2.{R} {WHITE}Android 14 o más: Opciones de desarrollador → «Desactivar restricciones de procesos secundarios».{R}",
            f"{YELLOW}3.{R} {WHITE}Android 12-13: Opciones de desarrollador → desactiva el «Monitor de procesos fantasma», o por adb:{R}",
            f"{CYAN}adb shell \"/system/bin/device_config put activity_manager max_phantom_processes 2147483647\"{R}",
            f"{CYAN}adb shell settings put global settings_enable_monitor_phantom_procs false{R}",
            f"{GREY}Sin PC: activa «Depuración inalámbrica», instala en Termux «pkg install android-tools» y usa adb pair / adb connect.{R}",
            f"{GREY}El juego ya limita las llamadas a termux-api. No usa wake-lock, para no gastar batería.{R}"], YELLOW); nap(2.5)

def _fin_seguro():
    try: os.remove(RUN_FLAG)
    except Exception: pass
    if shutil.which("termux-wake-unlock"): subprocess.Popen(["termux-wake-unlock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

if __name__ == '__main__':
    install_signals(); setup_completion(); _arranque_seguro()
    import atexit; atexit.register(_fin_seguro)
    try: main()
    except _QuitGame:
        try: save_profile()
        except Exception: pass
        try: show_outro()
        except Exception: print(f"\n\n  {ORANGE}Sesión finalizada.{R}\n")
    except SystemExit: pass
    except KeyboardInterrupt:
        try: show_outro()
        except Exception: print(f"\n\n  {ORANGE}Sesión finalizada.{R}\n")
