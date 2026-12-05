# -*- coding: utf-8 -*-
"""ElevenLabs (voz real) + efectos de radio/teléfono, sin dependencias. La clave NO va en el código:
variable ELEVENLABS_API_KEY o archivo elevenlabs_key.txt (permisos 600). Todo se guarda en caché en voz/el/ para gastar pocos créditos."""
import os, re, json, math, hashlib, random, struct, time, wave, threading, urllib.request, urllib.error
from numeros import hablar

HERE = os.path.dirname(os.path.abspath(__file__))
import rutas as RT
KEY_FILE = os.path.join(RT.CLAVES, "elevenlabs_key.txt"); CACHE = os.path.join(RT.VOCES, "el"); IDS_FILE = os.path.join(RT.DATOS, "voces_ids.json")
RATE = 22050; MODEL = os.environ.get("ELEVEN_MODEL", "eleven_multilingual_v2"); MAXCH = 240

# Voces prediseñadas de ElevenLabs (cámbialas con voces_ids.json: {"nyx": "<voice_id>", ...}; sirve también tu voz clonada)
DEFAULT_IDS = {"nyx": "FGY2WhTYpPnrIDTdsKH5", "byte": "CwhRBWXzGAHq8TQ4Fs17", "echo": "EXAVITQu4vr4xnSDxMaL",       # Laura, Roger, Sarah (voces predeterminadas actuales)
               "guardia": "JBFqnCBsd6RMkjVDRZzb", "torre": "nPczCjzI2devNBz1zQrb", "operadora": "cgSgspJ2msm6clMCkdW9",
               "ia": "IKne3meq5aSn9XLyUdCD", "padrino": "onwK4e9ZLuTAKqWW03F9"}       # El Padrino: Daniel (grave, británica-neutra, de narrador elegante)
POOL = ["cjVigY5qzO86Huf0OWal", "XB0fDUnXU5powFXDhCwa", "N2lVS1w4EtoT3dr4eOWO", "Xb7hH8MSUJpSbSDYk0k2", "TX3LPaxmHKxFdv7VOQHJ", "pqHfZKP75CvOlQylNhV4"]
# Candidatas que se prueban si la cuenta es gratis (en 2026 solo Sarah suele estar libre en el plan gratis)
KNOWN = ["EXAVITQu4vr4xnSDxMaL", "onwK4e9ZLuTAKqWW03F9", "FGY2WhTYpPnrIDTdsKH5", "CwhRBWXzGAHq8TQ4Fs17", "JBFqnCBsd6RMkjVDRZzb", "IKne3meq5aSn9XLyUdCD", "cgSgspJ2msm6clMCkdW9", "nPczCjzI2devNBz1zQrb", "XB0fDUnXU5powFXDhCwa"]

def get_key():
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not k and os.path.exists(KEY_FILE):
        try: k = open(KEY_FILE, encoding="utf-8").read().strip()
        except Exception: k = ""
    return k

def save_key(k):
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    with open(KEY_FILE, "w", encoding="utf-8") as f: f.write(k.strip() + "\n")
    try: os.chmod(KEY_FILE, 0o600)
    except Exception: pass

AUTO_FILE = os.path.join(RT.DATOS, "voces_auto.json")
def _auto_ids():
    try: return json.load(open(AUTO_FILE, encoding="utf-8")).get("ids") or []
    except Exception: return []

# Voces masculinas conocidas (prediseñadas) y cuáles prefiere cada personaje masculino, de más grave/elegante a menos
MALE_IDS = {"CwhRBWXzGAHq8TQ4Fs17", "JBFqnCBsd6RMkjVDRZzb", "nPczCjzI2devNBz1zQrb", "onwK4e9ZLuTAKqWW03F9", "IKne3meq5aSn9XLyUdCD", "TX3LPaxmHKxFdv7VOQHJ",
            "bIHbv24MWmeRgasZH58o", "cjVigY5qzO86Huf0OWal", "iP95p4xoKVk53GoZ742B", "pqHfZKP75CvOlQylNhV4", "N2lVS1w4EtoT3dr4eOWO"}
MALE_PREF = ["onwK4e9ZLuTAKqWW03F9", "nPczCjzI2devNBz1zQrb", "JBFqnCBsd6RMkjVDRZzb", "CwhRBWXzGAHq8TQ4Fs17", "pqHfZKP75CvOlQylNhV4", "IKne3meq5aSn9XLyUdCD"]
MALE_BASES = ("padrino", "byte", "torre", "guardia")

def _male_ids():
    try: return MALE_IDS | set(json.load(open(AUTO_FILE, encoding="utf-8")).get("male") or [])
    except Exception: return set(MALE_IDS)

def _base(name):
    """«nyx_acto_3» → «nyx», «padrino_white» → «padrino»: cada personaje conserva su voz en todas sus llamadas."""
    if name in DEFAULT_IDS: return name
    b = (name or "").split("_")[0]
    return b if b in DEFAULT_IDS else name

def voice_id(name):
    try:
        if os.path.exists(IDS_FILE):
            d = json.load(open(IDS_FILE, encoding="utf-8"))
            if name in d: return d[name]
            if _base(name) in d: return d[_base(name)]
    except Exception: pass
    auto = _auto_ids()                                     # voces que SÍ tiene tu cuenta (se descubren solas si las prediseñadas fallan)
    if auto and _base(name) in MALE_BASES:                 # los personajes masculinos usan voz de hombre si tu cuenta tiene alguna
        males = [i for i in auto if i in _male_ids()]
        if males:
            pref = [i for i in MALE_PREF if i in males]
            if _base(name) == "padrino": return (pref or males)[0]
            return males[(["byte", "torre", "guardia"].index(_base(name)) if _base(name) in ("byte", "torre", "guardia") else 0) % len(males)]
    if auto:
        order = ["nyx", "byte", "echo", "guardia", "torre", "operadora", "ia", "padrino"]; name = _base(name)
        return auto[(order.index(name) if name in order else int(hashlib.sha1((name or "x").encode()).hexdigest()[:6], 16)) % len(auto)]
    if _base(name) in DEFAULT_IDS: return DEFAULT_IDS[_base(name)]
    return POOL[int(hashlib.sha1((name or "x").encode()).hexdigest()[:6], 16) % len(POOL)]

_TRIED = {"v": False}
def discover_voices():
    """Busca en TU cuenta las voces que tu plan SÍ permite (probando cada una con 1 palabra) y las guarda en voces_auto.json."""
    _TRIED["v"] = True
    try:
        req = urllib.request.Request("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": get_key()})
        d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")).get("voices", [])
    except Exception: return []
    rank = {"cloned": 0, "generated": 1, "premade": 2}
    voz = [v for v in d if v.get("voice_id")]; prefer = [v for v in voz if v.get("category") in rank] or voz
    prefer.sort(key=lambda v: (rank.get(v.get("category"), 9), 0 if "es" in json.dumps(v.get("labels", {}) | {"vl": v.get("verified_languages", [])}).lower() else 1, v.get("name", "")))
    have = {v["voice_id"] for v in prefer}; prefer = prefer[:10] + [{"voice_id": k, "name": "predeterminada"} for k in KNOWN if k not in have]
    ok, names = [], []; male_found = []; meta = {v["voice_id"]: v for v in d if v.get("voice_id")}
    for v in prefer[:18]:
        try:
            body = json.dumps({"text": "Hola.", "model_id": MODEL, "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}).encode()
            r = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice_id']}?output_format=pcm_22050", data=body,
                                       headers={"xi-api-key": get_key(), "Content-Type": "application/json", "Accept": "audio/pcm"})
            if len(urllib.request.urlopen(r, timeout=20).read()) > 400:
                ok.append(v["voice_id"]); names.append(v.get("name"))
                if (meta.get(v["voice_id"], {}).get("labels") or {}).get("gender") == "male" or v["voice_id"] in MALE_IDS: male_found.append(v["voice_id"])
        except Exception: continue
        if len(ok) >= 6: break
    try:
        if ok: json.dump({"ids": ok, "names": names, "male": male_found}, open(AUTO_FILE, "w", encoding="utf-8"))
    except Exception: pass
    return ok

# ───────── uso / cuota ─────────
_Q = {"t": 0, "left": None, "limit": None, "err": None}
def usage(force=False):
    """(usados, límite) de caracteres del mes, o None. Cacheado 5 min."""
    if not get_key(): return None
    if not force and time.time() - _Q["t"] < 300 and _Q["left"] is not None: return _Q["limit"] - _Q["left"], _Q["limit"]
    try:
        req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": get_key()})
        d = json.loads(urllib.request.urlopen(req, timeout=8).read().decode())
        _Q.update(t=time.time(), limit=int(d["character_limit"]), left=int(d["character_limit"]) - int(d["character_count"]), err=None)
        return int(d["character_count"]), int(d["character_limit"])
    except Exception as e:
        _Q["err"] = str(e)[:60]; return None

def remaining():
    u = usage()
    return None if u is None else u[1] - u[0]

# ───────── efectos ─────────
def _hp(x, fc):
    rc = 1 / (2 * math.pi * fc); a = rc / (rc + 1 / RATE); y = 0.0; p = 0.0; out = []
    for v in x: y = a * (y + v - p); p = v; out.append(y)
    return out

def _lp(x, fc):
    rc = 1 / (2 * math.pi * fc); a = (1 / RATE) / (rc + 1 / RATE); y = 0.0; out = []
    for v in x: y += a * (v - y); out.append(y)
    return out

def _noise(ms, vol, lp=0.45, decay=False, rng=random):
    n = int(round(RATE * ms / 1000)); y = 0.0; out = []
    for i in range(n):
        y += lp * (rng.uniform(-1, 1) - y); out.append(y * vol * ((1 - i / n) ** 2 if decay else 1))
    return out

def fx_radio(x, seed=1):
    """Walkie/radio: banda 400-2800 Hz, saturación, siseo, chasquidos, ruido de squelch al abrir/cerrar y pitido final."""
    rng = random.Random(seed); y = _lp(_lp(_hp(x, 400), 2800), 3200)
    pk = max(1e-9, max(abs(v) for v in y)); y = [math.tanh(2.4 * v / pk) / math.tanh(2.4) for v in y]
    hiss = _noise(1000 * len(y) / RATE, 0.045, 0.35, rng=rng); hiss += [0.0] * (len(y) - len(hiss))
    for i in range(len(y)):
        y[i] = y[i] * 0.85 * (1 + 0.04 * math.sin(2 * math.pi * 7 * i / RATE)) + hiss[i]
        if rng.random() < 0.0004: y[i] += rng.uniform(-.3, .3)
    head = _noise(170, 0.5, 0.6, True, rng); tail = _noise(220, 0.45, 0.6, True, rng)
    beep = [0.22 * math.sin(2 * math.pi * 1000 * i / RATE) * min(1, i / 80, (int(RATE * .09) - i) / 80) for i in range(int(RATE * .09))]
    return head + [0.0] * int(RATE * .04) + y + [0.0] * int(RATE * .05) + beep + tail

def fx_phone(x, seed=1):
    rng = random.Random(seed); y = _lp(_hp(x, 300), 3400); hiss = _noise(1000 * len(y) / RATE, 0.02, 0.5, rng=rng)
    return [v * 0.95 + h for v, h in zip(y, hiss)]

def fx_cell(x, seed=1):
    """Móvil con mala cobertura: banda de teléfono, cuantización y pequeños cortes de paquetes."""
    rng = random.Random(seed); y = _lp(_hp(x, 320), 3300); y = [round(v * 40) / 40 for v in y]; i = 0
    while i < len(y):
        if rng.random() < 0.0006:
            n = int(RATE * rng.uniform(.03, .08))
            for k in range(i, min(len(y), i + n)): y[k] *= 0.05
            i += n
        i += 1
    hiss = _noise(1000 * len(y) / RATE, 0.025, 0.5, rng=rng)
    return [v + h for v, h in zip(y, hiss)] + _noise(120, 0.1, 0.5, True, rng)

def fx_clone(x, seed=1):
    """Voz clonada/sintética: modulación metálica leve, temblor y banda estrecha."""
    y = _lp(_hp(x, 250), 3600)
    return [v * (0.82 + 0.18 * math.sin(2 * math.pi * 55 * i / RATE)) * (1 + 0.05 * math.sin(2 * math.pi * 6 * i / RATE)) for i, v in enumerate(y)]

def fx_callcenter(x, seed=1):
    """Centro de llamadas: voz de teléfono con murmullo de oficina al fondo."""
    rng = random.Random(seed); y = fx_phone(x, seed); mur = _lp(_hp(_noise(1000 * len(y) / RATE, 1.0, 0.7, rng=rng), 300), 1400)
    return [v + m * 0.05 * (0.5 + 0.5 * math.sin(2 * math.pi * 3.1 * i / RATE + 1.3 * math.sin(i / 4000))) for i, (v, m) in enumerate(zip(y, mur))]

def fx_street(x, seed=1):
    """Llamada desde la calle: voz de teléfono con rumble de tráfico y viento."""
    rng = random.Random(seed); y = fx_cell(x, seed); rum = _lp(_noise(1000 * len(y) / RATE, 1.0, 0.9, rng=rng), 180)
    return [v + r * 0.2 * (0.7 + 0.3 * math.sin(2 * math.pi * 0.4 * i / RATE)) for i, (v, r) in enumerate(zip(y, rum))]

FX = {"radio": fx_radio, "phone": fx_phone, "cell": fx_cell, "clone": fx_clone, "callcenter": fx_callcenter, "street": fx_street}

_FXMAP = {"banco": "callcenter", "soporte": "callcenter", "hacienda": "callcenter", "inversion": "callcenter", "empleo": "callcenter", "premio": "callcenter",
          "clon3": "clone", "repartidor": "street", "accidente": "street", "luz": "cell", "familiar": "cell", "amigo": "cell",
          "sirena1": "cell", "sirena2": "cell", "sirena4": "cell", "nyx": "phone", "byte": "phone", "echo": "phone", "padrino": "phone"}
def fx_for(voice): return _FXMAP.get((voice or "").split("_")[0], "cell")

# ───────── síntesis con caché ─────────
def _read_wav(path):
    with wave.open(path, "rb") as w: fr = w.readframes(w.getnframes())
    return [s / 32768 for (s,) in struct.iter_unpack("<h", fr[:len(fr) - len(fr) % 2])]

def _write_wav(path, x):
    pk = max(1e-9, max(abs(v) for v in x)); g = 0.92 / pk if pk > 0.92 else 1.0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"                                      # se escribe aparte y se renombra: un corte nunca deja un audio roto
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v * g)) * 32767)) for v in x))
    os.replace(tmp, path)

_SIGLAS = {"IP": "i pe", "DNS": "de ene ese", "HTTP": "hache te te pe", "HTTPS": "hache te te pe ese", "SSH": "ese ese hache", "VPN": "ve pe ene", "USB": "u ese be", "SMS": "ese eme ese",
           "URL": "u erre ele", "CTF": "ce te efe", "IA": "i a", "PIN": "pin", "OSINT": "osint", "GPS": "ge pe ese", "NFC": "ene efe ce", "RFID": "erre efe i de", "SDR": "ese de erre",
           "WPA2": "u pe a dos", "WPA": "u pe a", "TCP": "te ce pe", "UDP": "u de pe", "SQL": "ese cu ele", "XSS": "equis ese ese", "API": "a pe i", "CPU": "ce pe u", "OTP": "o te pe",
           "MFA": "eme efe a", "2FA": "dos efe a", "PDF": "pe de efe", "APK": "a pe ca", "ARP": "a erre pe", "LAN": "lan", "WAN": "wan", "Wi-Fi": "guai fai", "WiFi": "guai fai", "wifi": "guai fai",
           "Wi‑Fi": "guai fai", "Bluetooth": "blutuz", "hacker": "yáquer", "hackers": "yáqueres", "phishing": "fishing", "malware": "malguer", "ransomware": "ransomguer", "firewall": "fáirguol",
           "login": "login", "router": "ruter", "Tor": "tor", "Tails": "teils", "Linux": "linus", "Parrot": "párrot", "Termux": "térmuks", "Android": "androide"}
_RE_SIG = re.compile(r"(?<![\w])(" + "|".join(re.escape(k) for k in sorted(_SIGLAS, key=len, reverse=True)) + r")(?![\w])")

def _humanizar(t):
    """Texto listo para sonar a español latino natural: siglas deletreadas, pausas con comas y sin símbolos raros."""
    t = _RE_SIG.sub(lambda m: _SIGLAS[m.group(1)], t)
    t = t.replace(" — ", ", ").replace("—", ", ").replace(" · ", ", ").replace("·", ",").replace(" / ", " o ").replace("→", ", ").replace("*", "").replace("_", " ")
    t = re.sub(r"\s+", " ", t).strip()
    return t if t[-1:] in ".?!…," else t + "."

def _clip(text):
    t = _humanizar(hablar(text).replace("«", "").replace("»", "").replace("`", "").strip())
    if len(t) <= MAXCH: return t
    cut = t[:MAXCH]; i = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    return cut[:i + 1] if i > 80 else cut.rsplit(" ", 1)[0]

def _pf(voice):
    """Si hay pocas voces disponibles (plan gratis), cada personaje cambia de tono para no sonar todos igual."""
    if _base(voice) == "padrino": return 0.96 if voice_id(voice) in _male_ids() else 0.74      # sin voz de hombre en la cuenta: se baja el tono
    if len(_auto_ids()) >= 4: return 1.0
    fijo = {"nyx": 1.05, "byte": 0.9, "echo": 1.0}
    return fijo.get(_base(voice)) or round(0.92 + (int(hashlib.sha1((voice or "x").encode()).hexdigest()[:4], 16) % 10) * 0.02, 2)

def _repitch(x, f):
    if abs(f - 1.0) < 0.02: return x
    n = int(len(x) / f); out = []
    for i in range(n):
        p = i * f; j = int(p); fr = p - j
        out.append(x[j] * (1 - fr) + (x[j + 1] if j + 1 < len(x) else x[j]) * fr)
    return out

def cache_path(text, voice, fx=None):
    """Clave ESTABLE: personaje + voz + efecto + texto. No depende del modelo ni del tono, así lo ya generado se reutiliza siempre
    (también entre «nyx_acto_1» y «nyx»). Si existe el archivo con la clave antigua, se usa ese."""
    t = _clip(text); b = _base(voice)
    h = hashlib.sha1(f"{b}|{voice_id(voice)}|{fx}|{t}" f"{'|h' + str(_pf(voice)) if b == 'padrino' else ''}".encode()).hexdigest()[:16]
    new = os.path.join(CACHE, f"{b}_{h}.wav")
    if not os.path.exists(new) and b != "padrino":
        old = os.path.join(CACHE, f"{voice}_{hashlib.sha1(f'{voice_id(voice)}|{fx}|{MODEL}|{t}|{_pf(voice)}'.encode()).hexdigest()[:16]}.wav")
        if os.path.exists(old): return old, t
    return new, t

def list_voices():
    """Voces de TU cuenta: [(id, nombre, género)], con las de hombre primero."""
    try:
        req = urllib.request.Request("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": get_key()})
        d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")).get("voices", [])
    except Exception: return []
    out = [(v["voice_id"], v.get("name", "?"), (v.get("labels") or {}).get("gender") or ("male" if v["voice_id"] in MALE_IDS else "?")) for v in d if v.get("voice_id")]
    return sorted(out, key=lambda x: (x[2] != "male", x[1]))

def set_voice(name, vid):
    """Fija la voz de un personaje (voces_ids.json). Sirve también para tu voz clonada."""
    try: d = json.load(open(IDS_FILE, encoding="utf-8"))
    except Exception: d = {}
    d[name] = vid; os.makedirs(os.path.dirname(IDS_FILE), exist_ok=True); json.dump(d, open(IDS_FILE, "w", encoding="utf-8"), indent=1)

def _index_add(path, voice, fx, t):
    """Índice legible de la biblioteca: archivo → personaje, efecto y texto."""
    try:
        fn = os.path.join(CACHE, "indice.json")
        try: d = json.load(open(fn, encoding="utf-8"))
        except Exception: d = {}
        d[os.path.basename(path)] = {"voz": _base(voice), "efecto": fx, "texto": t}
        tmp = fn + ".tmp"; json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, fn)
    except Exception: pass

def library():
    """(archivos, bytes) de la biblioteca de audios guardados."""
    try:
        fs = [f for f in os.listdir(CACHE) if f.endswith(".wav")]
        return len(fs), sum(os.path.getsize(os.path.join(CACHE, f)) for f in fs)
    except Exception: return 0, 0

def _index_find(voice, fx, t):
    """Busca en indice.json un audio ya generado con el mismo personaje, efecto y texto normalizado.
    No depende de la fórmula de hash (que puede cambiar con el juego) — así la biblioteca pre-generada
    y repartida con el repositorio sigue sirviendo aunque voice_id()/_pf()/el modelo cambien después."""
    try:
        d = json.load(open(os.path.join(CACHE, "indice.json"), encoding="utf-8"))
    except Exception: return None
    b = _base(voice)
    for fname, meta in d.items():
        if meta.get("voz") == b and meta.get("efecto") == fx and meta.get("texto") == t:
            p = os.path.join(CACHE, fname)
            if os.path.isfile(p): return p
    return None

LAST_ERR = {"msg": None}
_LOCK = threading.Lock()          # una petición a la vez: el plan gratis rechaza peticiones simultáneas (429)
def get_wav(text, voice="nyx", fx=None, net=True):
    """Ruta del .wav (de caché o recién generado) o None. Nunca lanza errores; LAST_ERR['msg'] dice qué pasó."""
    try:
        path, t = cache_path(text, voice, fx)
        if os.path.exists(path): return path
        found = _index_find(voice, fx, t)
        if found: return found
        if not net or not get_key() or not t: return None
        with _LOCK:
            if os.path.exists(path): return path                  # otra petición ya la generó mientras esperábamos
            found = _index_find(voice, fx, t)
            if found: return found
            return _fetch(path, t, text, voice, fx)
    except Exception: LAST_ERR["msg"] = "sin conexión con ElevenLabs"
    return None

_TMPL_RE = re.compile(r"\{(\w+)\}")

def split_template(t):
    """Divide una línea con marcadores («Hola {name}, bienvenido») en trozos: cada trozo de texto FIJO
    se puede cachear y reciclar entre jugadores y llamadas; los marcadores {…} quedan aparte."""
    return [s for s in re.split(r"(\{\w+\})", t or "") if s]

def get_wav_tmpl(template, voice="nyx", fx=None, net=True, resolve=None, synth=None):
    """Como get_wav(), pero para una línea con marcadores tipo {name}/{saludo}: cada trozo FIJO se busca
    o se genera una sola vez y se recicla para todos los jugadores; solo el trozo variable (normalmente
    el nombre) cambia por partida. `resolve(marcador)` debe devolver el texto de cada {marcador}.
    `synth(texto, ruta)` es el sintetizador de respaldo (voz del móvil) para un trozo sin caché ni clave;
    debe escribir un .wav en `ruta` y devolver True si lo logró. Devuelve la ruta del .wav final
    (ya guardado en caché para la próxima vez) o None si no se pudo armar nada."""
    if not template or "{" not in template: return get_wav(template, voice, fx, net=net)
    resolved = _TMPL_RE.sub(lambda m: (resolve(m.group(1)) if resolve else "") or "", template)
    wp = get_wav(resolved, voice, fx, net=False)                 # línea completa ya en caché (p.ej. generada antes por el admin)
    if wp: return wp
    pieces, tmp_files, completo = [], [], True
    for raw in split_template(template):
        if raw.startswith("{") and raw.endswith("}"):
            txt = (resolve(raw[1:-1]) if resolve else "") or ""
        else:
            txt = raw
        txt = txt.strip()
        if not txt or not re.search(r"\w", txt): continue           # solo puntuación/espacios suelto entre trozos: no se sintetiza, basta la pausa
        seg = get_wav(txt, voice, fx, net=net)
        if not seg and synth:
            tmp = os.path.join(CACHE, f"_tmp_{os.getpid()}_{len(pieces)}.wav")
            try:
                if synth(txt, tmp) and os.path.isfile(tmp): seg = tmp; tmp_files.append(tmp)
            except Exception: pass
        if seg: pieces.append(seg)
        else: completo = False                 # falta un trozo (sin caché, sin red y sin voz de respaldo): no se arma una línea incompleta
    if not completo:
        for p in tmp_files:                     # se descartan los trozos sueltos que sí se lograron: mejor nada aquí que una línea a medias
            try: os.remove(p)
            except Exception: pass
        return None                              # deja que quien llama use su propio respaldo (p.ej. la voz del móvil) con la línea completa
    try:
        x = []
        for i, p in enumerate(pieces):
            try: xi = _read_wav(p)
            except Exception: continue
            if i and x: x += [0.0] * int(RATE * 0.12)             # pausa corta y natural entre trozos
            x += xi
        for p in tmp_files:
            try: os.remove(p)
            except Exception: pass
        if not x: return None
        out, t = cache_path(resolved, voice, fx)
        _write_wav(out, x); _index_add(out, voice, fx, t)
        return out
    except Exception:
        for p in tmp_files:
            try: os.remove(p)
            except Exception: pass
        return None

_VAR = {"i": 0}
# variantes por si la API responde 400 con la configuración completa (se recuerda la que funciona)
def _variants(t):
    human = {"stability": 0.38, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True, "speed": 0.97}      # más expresiva y natural
    basic = {"stability": 0.5, "similarity_boost": 0.75}
    return [(MODEL, human, {}), (MODEL, basic, {}), ("eleven_flash_v2_5", {"stability": 0.42, "similarity_boost": 0.8}, {"language_code": "es"}), ("eleven_turbo_v2_5", basic, {"language_code": "es"})]

def _detail(he):
    try:
        raw = he.read().decode("utf-8", "ignore")
        try: d = json.loads(raw)
        except Exception: return raw.strip().replace("\n", " ")[:110]
        d = d.get("detail", d) if isinstance(d, dict) else d
        return (d.get("message") or d.get("status") or str(d))[:110] if isinstance(d, dict) else str(d)[:110]
    except Exception: return ""

def _fetch(path, t, text, voice, fx):
    try:
        left = remaining()
        if left is not None and left < len(t) + 50: LAST_ERR["msg"] = "créditos de ElevenLabs agotados este mes"; return None
        vs = _variants(t); raw = None; last = None
        order = [_VAR["i"]] + [i for i in range(len(vs)) if i != _VAR["i"]]
        for vi in order:
            model, vset, extra = vs[vi]
            body = json.dumps({"text": t, "model_id": model, "voice_settings": vset, **extra}).encode()
            req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id(voice)}?output_format=pcm_22050", data=body,
                                         headers={"xi-api-key": get_key(), "Content-Type": "application/json", "Accept": "audio/pcm"})
            for intento in range(3):
                try: raw = urllib.request.urlopen(req, timeout=25).read(); break
                except urllib.error.HTTPError as he:
                    if he.code == 429 and intento < 2: time.sleep(1.6 * (intento + 1)); continue
                    last = (he.code, _detail(he)); break
            if raw: _VAR["i"] = vi; break
            if last and last[0] != 400: break                      # solo se prueba otra variante ante un 400
        if not raw and last and last[0] in (400, 402, 404, 422) and not _TRIED["v"]:
            if discover_voices():                                   # las voces prediseñadas no sirven en tu cuenta: usa las tuyas
                req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id(voice)}?output_format=pcm_22050",
                      data=json.dumps({"text": t, "model_id": MODEL, "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}).encode(),
                      headers={"xi-api-key": get_key(), "Content-Type": "application/json", "Accept": "audio/pcm"})
                try: raw = urllib.request.urlopen(req, timeout=25).read()
                except urllib.error.HTTPError as he: last = (he.code, _detail(he))
                except Exception: pass
        if not raw:
            code, det = last or (0, "")
            LAST_ERR["msg"] = {401: "clave de ElevenLabs rechazada", 402: "tu plan no permite esas voces (usa voces propias o prediseñadas en voces_ids.json)", 404: "voz no encontrada (revisa voces_ids.json)", 422: "datos no válidos para la voz (revisa voces_ids.json)",
                               429: "demasiadas peticiones; espera un momento"}.get(code, f"ElevenLabs respondió {code}") + (f" · {det}" if det and code not in (401, 429) else "")
            return None
        x = [s / 32768 for (s,) in struct.iter_unpack("<h", raw[:len(raw) - len(raw) % 2])]
        if len(x) < 400: LAST_ERR["msg"] = "ElevenLabs devolvió un audio vacío"; return None
        x = _repitch(x, _pf(voice))
        if fx in FX: x = FX[fx](x, int(hashlib.sha1(t.encode()).hexdigest()[:4], 16))
        _write_wav(path, x); _index_add(path, voice, fx, t); _Q["left"] = None if _Q["left"] is None else max(0, _Q["left"] - len(t)); LAST_ERR["msg"] = None
        return path
    except Exception as e:
        LAST_ERR["msg"] = "sin conexión con ElevenLabs"
    return None

def prefetch(items):
    """Genera en segundo plano varias líneas [(texto, voz, fx)] (p. ej. mientras suena el timbre de una llamada)."""
    def run():
        for t, v, f in items:
            if get_wav(t, v, f) is None and LAST_ERR["msg"]: break
    threading.Thread(target=run, daemon=True).start()

def scene(lines, name):
    """Une varias líneas (voz, texto, fx) en un solo audio con silencios. Devuelve (ruta relativa, eventos [(t, texto)], duración, muestras) o None."""
    x = []; ev = []
    for voice, text, fx in lines:
        p = get_wav(text, voice, fx)
        if not p: return None
        ev.append((round(len(x) / RATE, 2), f"{voice.upper()}: {text[:70]}")); x += _read_wav(p) + [0.0] * int(RATE * .45)
    rel = os.path.join("simulaciones", f"scene_{name}.wav"); _write_wav(os.path.join(RT.AUDIO, rel), x)
    return rel.replace(os.sep, "/"), ev, len(x) / RATE, x

# Escenas de radio por módulo (ficticias, defensivas). Cada línea: (voz, texto, efecto)
R = "radio"
SCENES = {
 13: ("Radio: base y unidad", [("torre", "Base a unidad dos, ¿me recibe? Cambio.", R), ("nyx", "Unidad dos recibiendo, fuerte y claro. Detecto una señal sin identificar cerca de ciento cuarenta y seis megahercios. Cambio.", R),
      ("torre", "Recibido. Recuerde: solo recepción, no transmita en esa frecuencia. Anote y reporte. Cambio.", R), ("nyx", "Afirmativo, solo escucho y registro. Unidad dos, fuera.", R)]),
 18: ("Radio: torre y dron", [("torre", "Control a dron alfa, reporte de enlace. Cambio.", R), ("byte", "Control, aquí alfa. Pérdida momentánea de GPS, la posición salta cuatro kilómetros. Cambio.", R),
      ("torre", "Recibido. Posible interferencia. Mantenga altitud, active el regreso a casa y notifique a la autoridad. Cambio.", R), ("byte", "Regreso a casa activado. Alfa, fuera.", R)]),
 12: ("Llamada: falsa operadora (vishing)", [("operadora", "Buenas tardes, le llamo del departamento de seguridad de su banco. Detectamos un cargo extraño.", "phone"),
      ("operadora", "Para cancelarlo necesito que me dicte el código que le acaba de llegar por mensaje.", "phone"), ("echo", "Alerta: ningún banco pide ese código. Cuelga y llama tú al número oficial.", R)]),
 11: ("Radio: vigilante y central", [("guardia", "Central, aquí vigilante de ronda. La cámara tres no responde. Cambio.", R), ("echo", "Recibido. Está en una red sin segmentar con la contraseña de fábrica. Aíslela y cámbiela. Cambio.", R),
      ("guardia", "Entendido, procedo. Fuera.", R)]),
 14: ("Radio: auditoría inalámbrica", [("echo", "Equipo, veo dos redes con el mismo nombre en la cafetería. Una puede ser gemela. Cambio.", R), ("nyx", "Recibido. No te conectes; anota la señal y el fabricante, y reporta. Cambio.", R),
      ("echo", "Anotado. Fuera.", R)]),
 15: ("Radio: seguridad física", [("guardia", "Central, un desconocido entró detrás de un empleado sin pasar tarjeta. Cambio.", R), ("nyx", "Recibido. Es tailgating. Pida identificación con amabilidad y avise a seguridad. Cambio.", R),
      ("guardia", "Afirmativo, voy hacia allá. Fuera.", R)]),
 9:  ("Radio: respuesta a incidentes", [("echo", "SOC a equipo, tenemos una cuenta con accesos de madrugada. Cambio.", R), ("nyx", "Recibido. Contención primero: aísle el equipo, no apague nada y preserve la evidencia. Cambio.", R),
      ("echo", "Aislado. Empiezo la línea de tiempo. Fuera.", R)]),
}
DEFAULT_SCENE = ("Radio: tu mentor", [("nyx", "Base a recluta, ¿me recibe? Cambio.", R), ("byte", "Fuerte y claro. Listo para la siguiente misión. Cambio.", R), ("echo", "Recuerden: siempre con permiso y dentro del laboratorio. Fuera.", R)])
def scene_for(module): return SCENES.get(module) or SCENES.get({8: 9, 10: 9, 16: 9, 17: 9}.get(module, 0)) or DEFAULT_SCENE
