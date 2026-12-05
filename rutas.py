"""Carpetas ordenadas de GROWTHHACKING 3.0 ACADEMY y migración automática de archivos sueltos.

Academy/
├─ hackacademy.py y módulos .py ........ el código
├─ imagenes/ ........................... GIFs, imágenes y tu logo (logo_academia.png)
├─ audio/
│  ├─ efectos/ ......................... timbre, SMS, intro, victoria… (.wav)
│  ├─ voces/ ........................... voces de llamadas (tus .mp3 y la caché de ElevenLabs en voces/el/)
│  └─ simulaciones/ .................... radio, frecuencias y demás simulaciones de audio
├─ usuarios/ ........................... partidas guardadas (save_<jugador>.json)
├─ datos/ .............................. máquinas, flags, configuración y voces elegidas
│  └─ guias/ ........................... textos de ayuda y archivos de ejemplo
├─ claves/ ............................. claves de ElevenLabs, Groq, árbitro, GitHub y admin del bot (solo en tu dispositivo)
├─ registros/ .......................... error_log.txt y marca de sesión
└─ web/ ................................ mapa del planeta, perfil, constancias (PDF) y .zip
"""
import os, shutil, glob

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "imagenes")
AUDIO = os.path.join(HERE, "audio")
SFX = os.path.join(AUDIO, "efectos")
VOCES = os.path.join(AUDIO, "voces")
SIMS = os.path.join(AUDIO, "simulaciones")
USERS = os.path.join(HERE, "usuarios")
DATOS = os.path.join(HERE, "datos")
GUIAS = os.path.join(DATOS, "guias")
CLAVES = os.path.join(HERE, "claves")
LOGS = os.path.join(HERE, "registros")
WEB = os.path.join(HERE, "web")
TODAS = (IMG, SFX, VOCES, SIMS, USERS, GUIAS, CLAVES, LOGS, WEB)

_IMG_EXT = (".gif", ".png", ".jpg", ".jpeg")
_AUD_EXT = (".wav", ".mp3", ".ogg", ".opus", ".m4a")
_DATOS = {"flags.json", "maquinas.json", "lab_config.json", "voces_ids.json", "voces_auto.json", "arbitro_data.json", "tailscale.json", "accesos.json"}
_GUIAS = {"PLANTAR_FLAGS.txt", "voces_elevenlabs.txt", "flags.example.json", "lab_config.example.json"}
_CLAVES = {"groq_key.txt", "elevenlabs_key.txt", "arbitro.key", "arbitro.secret", "device.key", "openrouter.key", "telegram.key", "github.key", "admin_tg.key"}
_LOGS = {"error_log.txt", ".sesion_activa"}
_MOVIDOS = []


def _mover(src, dst):
    """Mueve src → dst sin pisar nada que ya exista. Devuelve True si movió."""
    try:
        if not os.path.exists(src) or os.path.exists(dst): return False
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(src, dst); _MOVIDOS.append(os.path.relpath(dst, HERE)); return True
    except Exception: return False


def _mover_carpeta(src, dst):
    """Mueve el contenido de una carpeta vieja a la nueva (fusionando) y borra la vieja si queda vacía."""
    if not os.path.isdir(src): return
    for raiz, _, archivos in os.walk(src):
        rel = os.path.relpath(raiz, src)
        for f in archivos: _mover(os.path.join(raiz, f), os.path.normpath(os.path.join(dst, rel, f)))
    for raiz, dirs, _ in os.walk(src, topdown=False):
        try: os.rmdir(raiz)
        except OSError: pass


def migrar():
    """Crea las carpetas y ordena los archivos sueltos de versiones anteriores. Seguro de repetir; devuelve cuántos movió."""
    for d in TODAS:
        try: os.makedirs(d, exist_ok=True)
        except Exception: pass
    try: os.chmod(CLAVES, 0o700)
    except Exception: pass
    _MOVIDOS.clear()
    try: nombres = os.listdir(HERE)
    except Exception: return 0
    for f in nombres:
        p = os.path.join(HERE, f)
        if not os.path.isfile(p): continue
        low = f.lower()
        if f in _CLAVES: _mover(p, os.path.join(CLAVES, f))
        elif f in _LOGS: _mover(p, os.path.join(LOGS, f))
        elif f in _DATOS: _mover(p, os.path.join(DATOS, f))
        elif f in _GUIAS: _mover(p, os.path.join(GUIAS, f))
        elif f.startswith("save_") and low.endswith(".json"): _mover(p, os.path.join(USERS, f))
        elif low.endswith(_IMG_EXT): _mover(p, os.path.join(IMG, f))
        elif low.endswith(".wav"): _mover(p, os.path.join(SFX, f))
    _mover_carpeta(os.path.join(HERE, "voz"), VOCES)
    _mover_carpeta(os.path.join(HERE, "audio_sim"), SIMS)
    try:
        leeme = os.path.join(HERE, "LEEME_CARPETAS.txt")
        if not os.path.exists(leeme): open(leeme, "w", encoding="utf-8").write(__doc__.strip() + "\n")
    except Exception: pass
    return len(_MOVIDOS)


def asset(name):
    """Ruta de un recurso por su nombre (imagen, sonido, voz…) en su carpeta; si aún está en la carpeta vieja, usa esa."""
    if os.path.isabs(name): return name
    low = name.lower(); base = os.path.basename(name)
    if name in ("voz", "voces"): return VOCES
    if name.startswith(("simulaciones/", "audio_sim/")): return os.path.join(SIMS, base)
    if "/" in name or os.sep in name: return os.path.join(HERE, name)
    if low.endswith(_IMG_EXT): new = os.path.join(IMG, name)
    elif low.endswith(_AUD_EXT): new = os.path.join(SFX, name)
    elif name in _DATOS: new = os.path.join(DATOS, name)
    elif name in _GUIAS: new = os.path.join(GUIAS, name)
    elif name in _CLAVES: new = os.path.join(CLAVES, name)
    elif name in _LOGS: new = os.path.join(LOGS, name)
    else: return os.path.join(HERE, name)
    old = os.path.join(HERE, name)
    return old if (not os.path.exists(new) and os.path.exists(old)) else new


def localizar(nombre, carpeta):
    """Para scripts sueltos (árbitro, generadores): el archivo en su carpeta nueva si existe; si no, junto al script."""
    nuevo = os.path.join(carpeta, nombre)
    return nuevo if os.path.exists(nuevo) or not os.path.exists(os.path.join(HERE, nombre)) else os.path.join(HERE, nombre)
