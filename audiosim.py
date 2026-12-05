# -*- coding: utf-8 -*-
"""Simulaciones de audio del laboratorio (todo sintetizado con la librería estándar, sin descargas).
Cada simulación devuelve (muestras, eventos): eventos = [(segundo, texto)] para animar la pantalla en sincronía."""
import math, os, random, struct, wave, re

RATE = 22050
TAU = 2 * math.pi

class Buf:
    def __init__(self): self.s = []; self.ev = []
    def t(self): return len(self.s) / RATE
    def mark(self, text): self.ev.append((round(self.t(), 3), text))
    def silence(self, ms): self.s += [0.0] * int(RATE * ms / 1000)
    def tone(self, f, ms, vol=0.5, f2=None, decay=0.0, shape="sin"):
        n = int(RATE * ms / 1000); ph = 0.0
        for i in range(n):
            ff = f if f2 is None else f + (f2 - f) * i / n
            ph += TAU * ff / RATE
            v = math.sin(ph) if shape == "sin" else (1.0 if math.sin(ph) >= 0 else -1.0)
            env = min(1, i / 120, (n - i) / 120) * ((1 - i / n) ** decay if decay else 1)
            self.s.append(v * vol * env)
    def dual(self, f1, f2, ms, vol=0.45):
        n = int(RATE * ms / 1000)
        for i in range(n):
            env = min(1, i / 100, (n - i) / 100)
            self.s.append((math.sin(TAU * f1 * i / RATE) + math.sin(TAU * f2 * i / RATE)) * 0.5 * vol * env)
    def noise(self, ms, vol=0.3, rng=None, lp=0.5):
        r = rng or random; n = int(RATE * ms / 1000); y = 0.0
        for i in range(n):
            y += lp * (r.uniform(-1, 1) - y); self.s.append(y * vol * 2)

def save(path, buf):
    peak = max(1e-9, max(abs(x) for x in buf.s)); g = 0.9 / peak if peak > 0.9 else 1.0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x * g)) * 32767)) for x in buf.s))

DTMF = {"1": (697, 1209), "2": (697, 1336), "3": (697, 1477), "4": (770, 1209), "5": (770, 1336), "6": (770, 1477),
        "7": (852, 1209), "8": (852, 1336), "9": (852, 1477), "*": (941, 1209), "0": (941, 1336), "#": (941, 1477)}
MORSE = {"A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
         "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
         "Y": "-.--", "Z": "--..", "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-", "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----."}

# ───────── generadores ─────────
def g_sonar():
    b = Buf()
    for k in range(3):
        b.mark("PING →"); b.tone(1250, 140, .6, decay=2.5); b.silence(500); b.mark("eco ←"); b.tone(1250, 100, .22, decay=2.5); b.silence(350)
        b.mark("eco lejano"); b.tone(1250, 90, .1, decay=2.5); b.silence(450)
    return b

def g_portscan():
    b = Buf(); r = random.Random(7); abiertos = {22: "SSH", 80: "HTTP", 443: "HTTPS", 3306: "MySQL"}
    for p in (21, 22, 23, 25, 53, 80, 110, 139, 443, 445, 3306, 8080):
        if p in abiertos: b.mark(f"puerto {p} ABIERTO · {abiertos[p]}"); b.tone(1500 + (p % 7) * 60, 160, .5, decay=1.5); b.tone(2000, 90, .35)
        else: b.mark(f"puerto {p} cerrado"); b.tone(380, 60, .25, decay=1)
        b.silence(150 + r.randint(0, 120))
    return b

def g_cifrado():
    b = Buf(); r = random.Random(11); notas = [392, 440, 523, 587, 659, 784]
    for i in range(20):
        b.mark("%02X" % r.randint(0, 255) + " " + "%02X" % r.randint(0, 255)); b.tone(r.choice(notas), 110, .4, decay=1.2); b.silence(35)
    b.mark("hash ✓"); b.tone(1046, 300, .5, decay=1)
    return b

def g_teclado():
    b = Buf(); r = random.Random(3); b.mark("escribiendo comandos…")
    for i in range(34):
        n = int(RATE * .022); b.s += [(r.uniform(-1, 1)) * .55 * (1 - j / n) ** 2 for j in range(n)]; b.silence(r.randint(40, 190))
    b.mark("ENTER"); b.tone(180, 60, .5, decay=2)
    return b

def g_alarma():
    b = Buf()
    for k in range(5): b.mark("⚠ ALERTA IDS: tráfico anómalo"); b.tone(760, 330, .55); b.tone(1020, 330, .55)
    return b

def g_cctv():
    b = Buf()
    for k in range(4): b.mark("REC ●"); b.tone(2100, 70, .35); b.silence(630)
    b.mark("movimiento detectado"); [ (b.tone(2600, 90, .5), b.silence(70)) for _ in range(3) ]
    return b

def g_dtmf():
    b = Buf(); b.mark("tono de marcar"); b.dual(350, 440, 700, .35); b.silence(150)
    for d in "5551234567": b.mark(f"[{d}]"); b.dual(*DTMF[d], 130); b.silence(80)
    b.mark("📞 conectando…"); b.silence(200)
    return b

def g_2600():
    b = Buf(); b.mark("línea libre"); b.dual(350, 440, 500, .3); b.silence(200)
    b.mark("2600 Hz · la línea creía que colgabas"); b.tone(2600, 1700, .5); b.silence(250)
    for d in "123": b.mark(f"MF {d}"); b.dual(*DTMF[d], 110, .4); b.silence(70)
    return b

def g_ring_busy():
    b = Buf()
    for k in range(2): b.mark("llamando… (tono de retorno)"); b.dual(440, 480, 2000, .4); b.silence(1000)
    for k in range(4): b.mark("ocupado"); b.dual(480, 620, 500, .4); b.silence(500)
    return b

def g_modem():
    b = Buf(); r = random.Random(5); b.mark("marcando"); [ (b.dual(*DTMF[d], 90), b.silence(60)) for d in "5559876" ]
    b.mark("ANSam · 2100 Hz"); b.tone(2100, 1100, .45); b.silence(150)
    b.mark("negociando V.22"); [ b.tone(r.choice((1200, 2200, 980, 1800)), 55, .35) for _ in range(30) ]
    b.mark("sincronizando"); b.tone(900, 700, .3, f2=2400); b.mark("conectado · datos"); b.noise(1100, .22, r, lp=.8)
    return b

def g_fm():
    b = Buf(); r = random.Random(9); b.mark("FM 88.0")
    seq = (523, 659, 784, 659, 523, 392)
    n = int(RATE * 7.0); ph = 0.0
    for i in range(n):
        t = i / RATE; f = 88.0 + min(t / 5.0, 1.0) * 10.1
        sig = max(0.0, 1 - abs(t - 5.2) / 1.1) if t < 6.3 else 1.0           # la emisora «aparece» al sintonizarla
        ph += TAU * seq[int(t * 3) % 6] / RATE
        noise = r.uniform(-1, 1) * (1 - sig * .9)
        b.s.append(.42 * (noise * .6 + math.sin(ph) * sig * (.8 + .2 * math.sin(TAU * 5 * t))))
        if i % int(RATE * .5) == 0: b.ev.append((round(t, 3), f"FM {f:.1f}"))
    b.mark("FM 98.1 · emisora sintonizada")
    return b

def g_morse(text="CQ DE LAB"):
    b = Buf(); u = 85
    for ch in text:
        if ch == " ": b.silence(u * 4); continue
        b.mark(f"{ch}  {MORSE[ch]}")
        for sym in MORSE[ch]: b.tone(700, u * (3 if sym == "-" else 1), .5, shape="sin"); b.silence(u)
        b.silence(u * 2)
    return b

def g_mando():
    b = Buf(); codes = {"fijo": "1011001110100101", "rolling": ["1011001110100101", "0100110001011010", "1110010010110001"]}
    b.mark("código FIJO: siempre igual → se puede repetir")
    for k in range(3):
        for c in codes["fijo"]: b.tone(1800 if c == "1" else 1200, 55, .4, shape="sq"); b.silence(25)
        b.silence(250)
    b.mark("ROLLING CODE: cada pulsación es distinta")
    for c0 in codes["rolling"]:
        for c in c0: b.tone(1800 if c == "1" else 1200, 55, .4, shape="sq"); b.silence(25)
        b.silence(250)
    return b

def g_wifi():
    b = Buf(); redes = (("CafeLibre", 1500), ("OFICINA_5G", 1900), ("CafeLibre", 1500), ("IoT_cam", 1100))
    for k in range(3):
        for ssid, f in redes: b.mark(f"beacon · {ssid}"); b.tone(f, 35, .45, decay=1); b.silence(120)
        b.silence(150)
    b.mark("⚠ dos redes «CafeLibre»: ¿gemela?")
    return b

def g_bluetooth():
    b = Buf(); b.mark("buscando dispositivos…")
    for f in (523, 659, 784): b.tone(f, 140, .45, decay=1)
    b.silence(250); b.mark("emparejado ✓")
    for f in (784, 1046): b.tone(f, 190, .45, decay=1)
    return b

def g_rfid():
    b = Buf(); b.mark("tarjeta acercada"); b.silence(300)
    for k in range(2): b.mark("lectura OK"); b.tone(2350, 140, .5); b.silence(150)
    b.mark("acceso concedido"); b.tone(1200, 450, .4, f2=1800)
    return b

def g_uart():
    b = Buf(); r = random.Random(13); b.mark("115200 baudios…")
    for t_ in ("U-Boot 2019.07", "Booting kernel…", "login:"):
        b.mark(t_)
        for _ in range(5): b.tone(r.choice((2400, 3000, 3600)), r.randint(20, 55), .3, shape="sq"); b.silence(r.randint(10, 40))
        b.silence(300)
    return b

def g_can():
    b = Buf(); r = random.Random(17)
    for k in range(10):
        b.mark(f"trama CAN ID 0x{r.choice((0x1A0, 0x2C4, 0x3F0, 0x7DF)):03X}")
        for _ in range(r.randint(3, 6)): b.tone(1000 + r.randint(0, 3) * 250, 18, .35, shape="sq"); b.silence(8)
        b.silence(r.randint(120, 260))
    return b

def g_dron():
    b = Buf(); n = int(RATE * 7.0); ph = [0.0, 0.0, 0.0]; r = random.Random(1)
    for i in range(n):
        t = i / RATE; rpm = 90 + 150 * min(1, t / 3.0) + 5 * math.sin(TAU * 0.7 * t)
        v = 0.0
        for k, m in enumerate((1, 2, 3)):
            ph[k] += TAU * rpm * m / RATE; v += math.sin(ph[k]) * (.5 / m)
        v *= (.75 + .25 * math.sin(TAU * rpm * 4 * t / 1.0 / 4)); v += r.uniform(-1, 1) * .08
        b.s.append(v * .5 * min(1, t / .4))
        if i == 0: b.ev.append((0, "motores armados"))
        if i == int(RATE * 3): b.ev.append((3.0, "despegue · hover"))
        if i == int(RATE * 5.5): b.ev.append((5.5, "vuelo estable"))
    return b

def g_gps():
    b = Buf()
    for k in range(4): b.mark(f"fix 3D · 8 satélites · pulso {k + 1}"); b.tone(1575 // 1.0 * 0.95, 70, .45, decay=1); b.silence(930)
    b.mark("⚠ posición salta 4 km: ¿spoofing?")
    for k in range(3): b.tone(2400, 70, .5); b.silence(200)
    return b

def g_telemetria():
    b = Buf(); r = random.Random(21)
    for k in range(8):
        ok = k not in (5,); b.mark(f"POSICION firma={'sí ✓' if ok else 'NO ✗'}")
        b.tone(1400, 50, .4); b.silence(40); b.tone(1700 if ok else 500, 50 if ok else 220, .4); b.silence(300)
    return b

def g_radar():
    b = Buf()
    for k in range(4): b.mark("barrido"); b.tone(300, 800, .35, f2=900); b.mark("contacto"); b.tone(1500, 90, .5, decay=2); b.silence(350)
    return b

def g_caja():
    b = Buf(); b.mark("transacción"); b.tone(988, 90, .5, decay=1.5); b.tone(1319, 380, .5, decay=1.5); b.silence(200)
    b.mark("transferencia sospechosa"); [ (b.tone(660, 120, .45), b.silence(90)) for _ in range(3) ]
    return b

def g_proceso():
    b = Buf(); r = random.Random(4)
    for i in range(24): b.mark("procesando…" if i < 22 else "respuesta lista"); b.tone(r.choice((600, 720, 880, 1040)), 60, .35, decay=1); b.silence(r.randint(30, 110))
    return b

def g_buzzer():
    b = Buf(); b.mark("lector de puerta"); b.tone(1000, 140, .5); b.silence(120); b.mark("acceso denegado"); b.tone(220, 500, .5, shape="sq")
    b.silence(250); b.mark("alguien entra detrás (tailgating)"); b.tone(1000, 140, .5); b.silence(900); b.tone(1000, 140, .5)
    return b

# id → (título, descripción, función, tipo de pantalla)
SIMS = {
 "sonar": ("Ping y eco", "Cada ping vuelve como eco: el host está vivo.", g_sonar, "eq"),
 "portscan": ("Escaneo de puertos", "Aguda = abierto · grave = cerrado.", g_portscan, "eq"),
 "cifrado": ("Datos cifrados", "Bytes que suenan: cifrar es convertir información en ruido.", g_cifrado, "eq"),
 "teclado": ("Teclado del atacante", "Ritmo de comandos tecleados en la shell.", g_teclado, "eq"),
 "alarma": ("Alarma del IDS", "Dos tonos alternos = alerta de intrusión.", g_alarma, "eq"),
 "cctv": ("Cámara IP", "Pitido de grabación y alerta de movimiento.", g_cctv, "eq"),
 "dtmf": ("Marcando un número (DTMF)", "Cada tecla = dos frecuencias a la vez.", g_dtmf, "keypad"),
 "2600": ("El tono de 2600 Hz", "Phreaking: el tono que engañaba a la central.", g_2600, "keypad"),
 "ring": ("Llamando y ocupado", "Tonos de retorno y de ocupado.", g_ring_busy, "eq"),
 "modem": ("Módem: el apretón de manos", "Marcado, 2100 Hz, negociación y datos.", g_modem, "eq"),
 "fm": ("Sintonizar una emisora FM", "Gira el dial: del ruido a la señal.", g_fm, "dial"),
 "morse": ("Telegrafía Morse", "Radioaficionados: CQ DE LAB.", g_morse, "morse"),
 "mando": ("Mando: código fijo vs rolling", "El fijo se repite igual; el rolling cambia siempre.", g_mando, "eq"),
 "wifi": ("Balizas Wi-Fi", "Cada red anuncia su nombre; ¿ves la gemela?", g_wifi, "eq"),
 "bluetooth": ("Emparejar Bluetooth", "Búsqueda y emparejamiento.", g_bluetooth, "eq"),
 "rfid": ("Tarjeta RFID", "Lectura y acceso concedido.", g_rfid, "eq"),
 "uart": ("Consola UART", "Bursts a 115200 baudios en un puerto serie.", g_uart, "eq"),
 "can": ("Bus CAN de un coche", "Tramas con IDs de centralita.", g_can, "eq"),
 "dron": ("Motores de un dron", "Arranque, despegue y vuelo estable.", g_dron, "eq"),
 "gps": ("Pulsos GPS y salto", "Posición estable… y de pronto, un salto.", g_gps, "eq"),
 "telemetria": ("Telemetría firmada", "Alta = firma válida · grave = sin firma.", g_telemetria, "eq"),
 "radar": ("Radar de barrido", "Barrido y contacto.", g_radar, "eq"),
 "caja": ("Movimiento de dinero", "Transacción y alerta de transferencia rara.", g_caja, "eq"),
 "proceso": ("Procesando datos", "Pitidos de un sistema trabajando.", g_proceso, "eq"),
 "buzzer": ("Lector de puerta", "Acceso denegado y tailgating.", g_buzzer, "eq"),
}

MODULE_SIMS = {1: ["sonar", "teclado"], 2: ["portscan", "sonar"], 3: ["cifrado", "teclado"], 4: ["modem", "alarma"], 5: ["teclado", "portscan"],
    6: ["proceso"], 7: ["proceso"], 8: ["alarma", "portscan"], 9: ["alarma", "teclado"], 10: ["proceso", "alarma"],
    11: ["cctv", "alarma"], 12: ["dtmf", "2600", "ring", "modem"], 13: ["fm", "morse", "mando"], 14: ["wifi", "bluetooth", "rfid"],
    15: ["uart", "can", "buzzer"], 16: ["alarma", "radar"], 17: ["proceso", "cifrado"], 18: ["dron", "gps", "telemetria"], 19: ["cifrado", "proceso"],
    20: ["radar", "proceso"], 23: ["cifrado", "radar", "proceso"], 21: ["caja", "radar"], 22: ["radar", "proceso"]}
LEVEL_SIMS = {55: ["2600", "dtmf", "modem"], 56: ["dtmf", "ring"], 57: ["ring", "caja"], 58: ["ring", "dtmf"], 59: ["fm", "morse"], 60: ["fm", "morse"], 61: ["mando", "fm"],
              62: ["mando", "fm"], 63: ["wifi"], 64: ["wifi"], 65: ["bluetooth"], 66: ["rfid"], 67: ["uart"], 68: ["uart"], 69: ["buzzer", "rfid"], 70: ["can"],
              79: ["telemetria", "dron"], 80: ["gps"], 78: ["dron"]}

def sims_for(level_id, module):
    return LEVEL_SIMS.get(level_id) or MODULE_SIMS.get(module, ["proceso"])

def ensure(folder, sid):
    """Genera (una vez) el .wav de la simulación y devuelve (ruta relativa, eventos, duración)."""
    title, desc, fn, kind = SIMS[sid]; rel = os.path.join("simulaciones", f"{sid}.wav"); path = os.path.join(folder, rel)
    b = fn(); dur = len(b.s) / RATE
    if not os.path.exists(path): save(path, b)
    return rel.replace(os.sep, "/"), b.ev, dur, b

def energy(samples, step=0.05):
    n = int(RATE * step); out = []
    for i in range(0, len(samples) - n, n): w = samples[i:i + n]; out.append(min(1.0, math.sqrt(sum(x * x for x in w) / n) * 3.2))
    return out
