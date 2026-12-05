"""Modo Historia + equipo simulado (offline). Solo datos y lógica; la interfaz vive en hackacademy.py."""
import random, re, hashlib

TEAM_NAME = "SOMBRA"
RIVAL_NAME = "CIPHER"
NPC = {
    "nyx":  {"name": "Nyx",  "role": "Líder · White Hat",    "icon": "🥋", "color": 255},
    "byte": {"name": "Byte", "role": "Red Team · Black Hat", "icon": "🥷", "color": 196},
    "echo": {"name": "Echo", "role": "Analista · Gray Hat",  "icon": "🕵️‍♂️", "color": 245},
    "padrino": {"name": "El Padrino", "role": "Mentor · GrowthHacking 3.0", "icon": "🎩", "color": 220},
    "cebolla": {"name": "Cebolla", "role": "Contacto · deep web (Tor)", "icon": "🧅", "color": 96},
    "ajo":  {"name": "Ajo",  "role": "Contacto · I2P (garlic)",  "icon": "🧄", "color": 65},
}

# ── Contactos de la deep web (Tor) e I2P: un mensaje educativo al completar el nivel que los presenta, una sola vez ──
DEEPWEB_MSG = {
    142: ("cebolla", "Vi que verificaste una dirección .onion v3. Apunte: Tor cifra y oculta tu RUTA en la red, no borra tu identidad. "
                  "Si te autenticas en algo con tu nombre real al otro lado del circuito, ese anonimato de red no sirvió de nada."),
    194: ("ajo", "Bienvenido al enrutado AJO (garlic). Aquí no hay un único circuito como en Tor: cada túnel es de un solo sentido "
                 "(uno para enviar, otro para recibir) y varios mensajes viajan empaquetados juntos en cada salto. Más lento, más difícil de correlacionar."),
    195: ("ajo", "Un eepsite .i2p solo existe DENTRO de I2P: tu DNS normal nunca lo va a resolver y fuera del router I2P no se abre. "
                 "Fuera de este laboratorio, jamás reveles qué eepsites visitas: la propia lista ya es información sensible."),
}
# ── El arte de la guerra (Sun Tzu): una frase en cada llamada ──
SUNTZU = [
    ("Conoce a tu enemigo y conócete a ti mismo, y en cien batallas no correrás peligro.", "conoce"),
    ("La suprema excelencia no consiste en ganar cien batallas, sino en vencer al enemigo sin combatir.", "sin_combatir"),
    ("Toda la guerra se basa en el engaño.", "engano"),
    ("Los que vencen son los que ganan primero y luego buscan la batalla.", "prepara"),
    ("La velocidad es la esencia de la guerra.", "velocidad"),
    ("Si conoces el terreno y conoces el cielo, tu victoria será completa.", "terreno"),
    ("Que tu plan sea oscuro e impenetrable como la noche, y cuando te muevas, cae como el rayo.", "noche"),
    ("En medio del caos también hay oportunidad.", "caos"),
    ("Quien no conoce al enemigo ni se conoce a sí mismo, perderá todas las batallas.", "ignorar"),
    ("El buen guerrero se hace invencible primero y espera el momento en que el enemigo pueda ser vencido.", "invencible"),
    ("Lo supremo es atacar la estrategia del enemigo; lo peor, asediar sus ciudades.", "estrategia"),
    ("Sé extremadamente sutil, hasta no tener forma; sé extremadamente misterioso, hasta no tener sonido.", "sutil"),
]
# ── Código Bushido (las siete virtudes del samurái): frase propia de El Padrino inspirada en cada virtud, no una traducción literal de un libro ──
BUSHIDO = [
    ("Gi · Rectitud: toma la decisión correcta, no la más cómoda, sobre todo cuando nadie te está mirando.", "rectitud"),
    ("Yu · Valor: el verdadero valor del analista es reportar el error propio con la misma firmeza que el ajeno.", "valor"),
    ("Jin · Benevolencia: protege a quien depende de tu sistema; esa es la razón de ser de la ciberseguridad.", "benevolencia"),
    ("Rei · Respeto: respeta el alcance que te dieron, incluso cuando el hallazgo tienta a ir más lejos.", "respeto"),
    ("Makoto · Honestidad: un informe honesto, aunque incómodo, vale más que uno elegante y a medias.", "honestidad"),
    ("Meiyo · Honor: tu honor como profesional se mide por lo que haces cuando nadie audita tu trabajo.", "honor"),
    ("Chugi · Lealtad: sé leal al equipo y a la verdad, no a la versión que más te convenga.", "lealtad"),
]
SUN_SCAM = ["engano", "ignorar", "conoce"]       # para los simulacros de estafa: la frase se muestra en pantalla, no la dice el estafador

_SUN_FALLBACK = {"assigned": {}, "decks": {}}
FRASES = SUNTZU + BUSHIDO                         # repertorio combinado: El arte de la guerra + Código Bushido

def sun_quote(seed="", pool=None, state=None):
    """Frase estable por llamada (misma llamada, misma frase) y SIN repetirse entre llamadas hasta agotar las 19 frases
    (12 de El arte de la guerra + 7 del Código Bushido). `state` es un dict persistente (p. ej. PROFILE['sun_state'])
    con 'assigned' y 'decks'; sin él, se usa uno en memoria."""
    st = state if isinstance(state, dict) else _SUN_FALLBACK
    st.setdefault("assigned", {}); st.setdefault("decks", {})
    deck_key = "-".join(sorted(pool)) if pool else "*"
    key = f"{seed}|{deck_key}"
    if key in st["assigned"]: return st["assigned"][key]
    deck = st["decks"].get(deck_key) or []
    if not deck:
        base = [q[0] for q in FRASES if not pool or q[1] in pool]
        random.shuffle(base); deck = base
    q = deck.pop()
    st["decks"][deck_key] = deck; st["assigned"][key] = q
    return q

def sun_attribution(quote):
    """Frase de atribución correcta según de dónde salió la máxima (El arte de la guerra o el Código Bushido)."""
    if any(q[0] == quote for q in SUNTZU): return f"Como escribió Sun Tzu en El arte de la guerra: «{quote}»"
    return f"Como enseña el Código Bushido: «{quote}»"

def sun_title(quote):
    return "EL ARTE DE LA GUERRA · Sun Tzu" if any(q[0] == quote for q in SUNTZU) else "EL CÓDIGO BUSHIDO"

MODULE_NPC = {1: "nyx", 2: "echo", 3: "nyx", 4: "nyx", 5: "byte", 6: "echo", 7: "nyx", 8: "nyx", 9: "echo", 10: "nyx", 11: "nyx", 12: "echo", 13: "byte", 14: "byte", 15: "echo", 16: "nyx", 17: "byte", 18: "echo", 19: "nyx", 20: "echo", 21: "nyx", 22: "byte"}

ACTS = [
    {"title": "NODO ZERO", "intro": [
        "Lunes, 03:12. En la red del laboratorio 10.13.37.0/24 aparece un host que nadie recuerda haber creado.",
        "Eres recluta del equipo SOMBRA. Nyx lidera, Byte piensa como atacante y Echo analiza evidencias.",
        "Antes de investigar hay que dominar la terminal y mapear la red. Siempre con autorización."],
     "outro": ["Mapa completo: el host misterioso se llama ghost01 y lleva meses encendido.",
               "Nadie lo vigila. Alguien lo dejó olvidado… y eso ya es un hallazgo."]},
    {"title": "LAS HUELLAS", "intro": [
        "ghost01 guarda hashes de contraseñas y cookies de sesión de cuentas reales de GrowthHacking 3.0 Academy.",
        "Para saber si hay riesgo, Echo necesita que entiendas hashes, cifrado, certificados y cómo se protege la web."],
     "outro": ["Los hashes eran MD5 sin sal y las cookies viajaban sin protección.",
               "No hubo robo… pero pudo haberlo. Toca blindar la infraestructura."]},
    {"title": "LA FORTALEZA", "intro": [
        "Mientras Echo aísla ghost01, Nyx pide endurecer los servidores: firewall, SSH, privilegios mínimos y segmentación.",
        "Cada puerto cerrado y cada permiso recortado es una puerta menos para cualquiera que venga de fuera."],
     "outro": ["web01 y db01 quedan blindados.",
               "Esa noche el log se enciende: alguien está probando credenciales contra el laboratorio."]},
    {"title": "INCIDENTE", "intro": [
        "Alerta (simulada): intento de intrusión en curso. Hay que contener sin destruir evidencia y reconstruir la línea de tiempo.",
        "Byte ayuda a pensar como el atacante; Echo ordena las pruebas; tú decides qué es relevante."],
     "outro": ["Era una cuenta de un exbecario con permisos de sobra.",
               "Mínimo privilegio y revocar accesos a tiempo lo habrían evitado. Lección aprendida, equipo."]},
    {"title": "ÉTICA Y ESTÁNDARES", "intro": [
        "El incidente deja una lección: el problema no era solo técnico. Hacen falta reglas claras, permisos y un buen informe.",
        "Ética, divulgación responsable, alcance y estándares: lo que distingue a un profesional de un aficionado."],
     "outro": ["El informe está listo, pero ghost01 no estaba solo.",
               "GrowthHacking 3.0 Academy detecta cámaras, una centralita y equipos de radio que nadie había inventariado."]},
    {"title": "SEÑALES EN EL AIRE", "intro": [
        "ghost01 era la punta del iceberg: cámaras IP, una centralita VoIP y receptores de radio sin vigilar.",
        "Auditaremos todo lo que ve, oye o emite: cámaras, teléfonos y espectro. Solo recepción, solo laboratorio."],
     "outro": ["Cámaras aisladas, SIP blindado y el espectro bajo control.",
               "Quedan los accesos inalámbricos y el hardware: lo que se toca con las manos."]},
    {"title": "TERRENO FÍSICO Y EXAMEN", "intro": [
        "Wi-Fi, Bluetooth, tarjetas, consolas olvidadas, firmware y puertas físicas. La superficie completa de GrowthHacking 3.0 Academy.",
        "Después del último nivel, el informe final: todo lo aprendido en una sola auditoría."],
     "outro": ["Lo físico queda cubierto. Pero el terreno cambia deprisa.",
               "Ahora la IA escribe correos, analiza código y hasta pilota drones. Toca entender la nueva frontera."]},
    {"title": "IA Y DRONES: LA NUEVA FRONTERA", "intro": [
        "Los asistentes de IA aceleran el trabajo del analista, pero también inventan cosas y pueden ser engañados con un simple texto escondido.",
        "Los drones añaden una superficie nueva: radio, GPS y firmware en el aire. Aquí solo analizas registros y defiendes, siempre dentro de la ley."],
     "outro": ["Aprendiste a validar a la IA, a detectar un agente engañado y a defender el espacio aéreo sin cruzar la línea legal.",
               "Queda la infraestructura moderna: nube, APIs y la cadena de suministro."]},
    {"title": "NUBE, SUMINISTRO Y EXAMEN", "intro": [
        "Buckets públicos, secretos en repositorios, APIs que no comprueban propietario, dependencias vulnerables y contenedores con demasiados privilegios.",
        "Después, el informe final: todo lo aprendido en una sola auditoría."],
     "outro": ["La infraestructura moderna queda bajo control.",
               "Falta lo que une todas las piezas: la inteligencia. Saber qué preguntar, dónde mirar y cómo concluir."]},
    {"title": "OSINT Y EL CICLO DE INTELIGENCIA", "intro": [
        "Todo investigador empieza por una pregunta. Aprenderás fuentes abiertas, metadatos, geolocalización, verificación y análisis de hipótesis.",
        "Regla de oro: solo lo público, con respeto a la ley y a las personas."],
     "outro": ["Ya sabes recolectar, verificar y concluir con método.",
               "Ahora toca seguir el dinero y mirar otras formas de inteligencia."]},
    {"title": "DINERO Y OTRAS INTELIGENCIAS", "intro": [
        "Lavado de dinero, empresas pantalla, blockchain, amenazas, metadatos, imágenes públicas y fuentes humanas, siempre con ética.",
        "Después, el informe final: todo lo aprendido en una sola auditoría."],
     "outro": ["Informe entregado. SOMBRA pasa de recluta a equipo certificado.",
               "Hackear para proteger: esa fue siempre la misión. Nos vemos en el próximo laboratorio."]},
]

PROLOGUE = [
    "GrowthHacking 3.0 Academy · Nodo Zero · Parrot OS.",
    "Te asignan al equipo SOMBRA. Aquí se aprende como lo hacen los profesionales: en laboratorio, con permiso y con ética.",
    "Nyx te dará las misiones, Byte te enseñará cómo piensa un atacante y Echo te ayudará a leer las pruebas.",
    "Tu equipo te escribirá mensajes durante el camino. Responde cuando quieras desde [C] o [M].",
]

SPECIAL = {
    1:  ("nyx",  "Bienvenido a SOMBRA. Tu shell es tu bisturí: empieza por lo básico y escribe cada comando tú mismo."),
    2:  ("byte", "Antes de tocar nada, un atacante pregunta: ¿está vivo? Hazlo tú, pero solo dentro del laboratorio."),
    12: ("echo", "Los logs cuentan la historia completa de un servidor. Busca patrones, no líneas sueltas."),
    36: ("nyx",  "Cerrar lo que no se usa es la defensa más barata que existe. Manos al firewall."),
    42: ("echo", "Alerta real simulada. Respira, ordena y encuentra quién, cuándo y desde dónde."),
    88: ("echo", "OSINT no es curiosear: es un ciclo con pregunta, método y límites legales."),
    96: ("nyx", "Sigue el dinero: casi todo delito deja un rastro financiero."),
    135: ("byte", "Los hábitos del adversario pesan más que sus herramientas. Aprende a leerlos."),
    71: ("byte", "La IA es un copiloto, no un piloto automático. Te propone; tú validas con evidencia."),
    78: ("echo", "Drones: observa el registro, defiende el espacio aéreo y respeta la ley. Nunca interfieras señales."),
    83: ("nyx", "La nube y el código también son infraestructura. Inventaría, restringe y vigila."),
    51: ("nyx",  "Nuevo terreno: dispositivos conectados. Lo que no está inventariado, no está protegido."),
    55: ("echo", "Un poco de historia: el phreaking enseñó por qué no se mezcla el control con los datos."),
    59: ("byte", "Escuchar es legal; interferir no. Aquí solo recibimos y analizamos."),
    63: ("byte", "Redes inalámbricas: aprende a leer un escaneo antes de confiar en un nombre de red."),
    67: ("echo", "Lo físico manda: una consola olvidada vale más que mil contraseñas. Revisa la evidencia."),
    50: ("nyx",  "Último examen. Aplica todo lo aprendido: alcance, evidencia y recomendaciones. Confío en ti."),
}

OPEN = {
    "nyx":  ["Recluta, nueva misión: «{t}». {c}", "Nos toca «{t}». {c}", "Objetivo en pantalla: «{t}». {c}"],
    "byte": ["Piénsalo como atacante: «{t}». {c} Luego defiende.", "«{t}»: así lo vería un intruso. {c}"],
    "echo": ["Tengo material para «{t}». {c}", "Revisa con calma «{t}». {c}"],
}
GOOD = ["Limpio. Así se hace.", "Eso es nivel profesional.", "Sin pistas y sin fallos, bien jugado.", "Directo al grano, me gusta."]
OK = ["Bien resuelto. Revisa lo que te costó y repítelo mentalmente.", "Superado. La práctica hace al analista.", "Misión cumplida; la próxima intenta con menos pistas."]
ROUGH = ["Lo lograste, que es lo que cuenta. Repasa `man` de la herramienta antes de seguir.", "Con calma: cada fallo enseña algo. Vuelve a este nivel cuando quieras mejorar la nota."]

def act_of(level_id, order):
    return min(len(ACTS), order.index(level_id) // 10 + 1)

def act_levels(act, order):
    return order[(act - 1) * 10: act * 10]

def _short(text, n=120):
    first = re.split(r"(?<=[.:])\s", text)[0]
    return first if len(first) <= n else first[:n - 1].rstrip() + "…"

MENTOR = {"white": "nyx", "black": "byte", "gray": "echo"}      # quién te guía y te felicita según tu personaje

OPEN_M = {
    "nyx":  ["Recluta, nueva misión: «{t}». {c} Piensa en proteger.", "Nos toca «{t}». {c} Primero lo que hay que defender.", "Objetivo en pantalla: «{t}». {c}"],
    "byte": ["Piénsalo como atacante: «{t}». {c} Luego, cierra la puerta que encontraste.", "«{t}»: así lo vería un intruso. {c}", "Misión «{t}». {c} Busca el punto débil, solo en el laboratorio."],
    "echo": ["Tengo material para «{t}». {c} Contrasta y no te quedes con la primera pista.", "Revisa con calma «{t}». {c}", "«{t}»: evidencia primero, conclusiones después. {c}"],
}
GOOD_M = {
    "nyx":  ["Limpio. Así se defiende.", "Sin pistas y sin fallos: eso es nivel profesional.", "Bien hecho, recluta. El equipo duerme más tranquilo."],
    "byte": ["Directo a la yugular. Me gusta cómo piensas.", "Ni una pista, ni un fallo. Así entra un buen operador.", "Limpio y rápido. Ahora imagina cómo lo taparía el defensor."],
    "echo": ["Análisis impecable: sin pistas y sin errores.", "Buen criterio. Las pruebas encajan.", "Exacto. Esa es la lectura correcta de la evidencia."],
}
OK_M = {
    "nyx":  ["Bien resuelto. Repasa lo que te costó y repítelo mentalmente.", "Superado. La práctica hace al defensor."],
    "byte": ["Lo conseguiste. La próxima, con menos ayuda.", "Entraste. Pule la técnica y irá más fino."],
    "echo": ["Resuelto. Revisa dónde dudaste: ahí está lo que aprender.", "Correcto. Con más método irá con menos pistas."],
}
ROUGH_M = {
    "nyx":  ["Lo lograste, que es lo que cuenta. Repasa `man` antes de seguir.", "Con calma: cada fallo enseña. Vuelve cuando quieras mejorar la nota."],
    "byte": ["Costó, pero entraste. Un atacante paciente siempre gana: repasa `man` y repite.", "Fallaste, aprendiste. Vuelve a probarlo con otra ruta."],
    "echo": ["Terminaste, aunque con tropiezos. Relee la evidencia y `man` de la herramienta.", "Los errores también son datos. Revisa qué los causó."],
}

def level_message(lvl, tools, mentor=None):
    c = _short(lvl["learn"][0]) + (f" Herramientas: {', '.join(tools)}." if tools else "")
    if mentor is None:
        if lvl["id"] in SPECIAL: return SPECIAL[lvl["id"]]
        npc = MODULE_NPC.get(lvl["module"], "nyx"); return npc, random.choice(OPEN[npc]).format(t=lvl["title"], c=c)
    sp = SPECIAL.get(lvl["id"])
    if sp and sp[0] == mentor: return sp
    return mentor, random.choice(OPEN_M[mentor]).format(t=lvl["title"], c=c)

def reaction(res, mentor=None):
    hints, fails = res["hints"], res["fails"]
    npc = mentor or random.choice(["nyx", "byte", "echo"]); m = mentor or "nyx"
    if hints == 0 and fails == 0: pool = GOOD_M[m] if mentor else GOOD
    elif hints + fails >= 4: pool = ROUGH_M[m] if mentor else ROUGH
    else: pool = OK_M[m] if mentor else OK
    return npc, random.choice(pool)

def _h(*parts): return int(hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:6], 16)

def team_sim(player, done, points, total=50):
    """Marcador simulado y estable: tus compañeros avanzan cerca de ti; CIPHER, el rival, pelea el liderato."""
    rows = []
    for key, off in (("nyx", 2), ("byte", 1), ("echo", 0)):
        n = max(0, min(total, done + off - (_h(player, key) % 3)))
        rows.append((NPC[key]["name"], n, n * 92 + (_h(player, key, 1) % 40)))
    rival = max(0, min(total, int(done * 1.15) + 2))
    team_pts = points + sum(r[2] for r in rows)
    return {"team": team_pts, "rows": rows, "rival": (RIVAL_NAME, rival, rival * 4 * 92 + 60 + (_h(player, "r") % 80))}

def sim_reply(text, ctx):
    """Respuesta de los NPC a lo que escribe el jugador. Nunca entrega soluciones."""
    t = re.sub(r"[^a-záéíóúñ0-9 ]", "", text.lower())
    out = []
    def say(k, m): out.append((k, m))
    ment = ctx.get("mentor")
    if re.search(r"\b(hola|buenas|hey|saludos)\b", t): say("nyx", f"Hola, {ctx['player']}. ¿Listo para la siguiente misión?")
    elif re.search(r"pista|ayuda|atasc|no se|no puedo|help", t):
        say("echo", f"Usa `hint` dentro del nivel (resta puntos) o `man <herramienta>`. Primero relee el objetivo con `goal`.")
        say("byte", "Si no sabes por dónde empezar, pregunta qué querría ver un atacante primero y empieza por ahí.")
    elif re.search(r"siguiente|next|recomend|que hago|qué hago", t):
        if ctx["next_id"]: say("nyx", f"Te recomiendo el nivel {ctx['next_id']:02d}: «{ctx['next_title']}». Es el siguiente de tu camino.")
        else: say("nyx", "Completaste tu camino. Pulsa [V] para ver todos los niveles o [X] para cambiar de personaje.")
    elif re.search(r"punto|rango|rank|score|cuanto", t):
        say("echo", f"Llevas {ctx['points']} pts y rango {ctx['rank']}. {ctx['done']}/{ctx['total']} niveles de tu vista.")
    elif re.search(r"equipo|team|quienes|quiénes|compa", t):
        say("nyx", f"SOMBRA somos tres: yo (White Hat), Byte (Black Hat), Echo (Gray Hat) y tú. Mira [T] para el marcador.")
    elif re.search(r"historia|acto|capitulo|capítulo|trama", t):
        say("echo", f"Vamos en el Acto {ctx['act']}: {ctx['act_title']}. Abre [H] para repasar la historia.")
    elif re.search(r"gracias|thx|genial|buen", t): say("byte", "De nada. Defender también se disfruta.")
    elif re.search(r"ghost|fantasma|intruso", t): say("echo", "ghost01 sigue en investigación. Cada nivel nos acerca a quién lo dejó encendido.")
    elif re.search(r"hack|ataque|exploit|vulnerab", t):
        say("byte", "Todo lo que practicamos es en el laboratorio y con autorización. Fuera de ahí, se pide permiso por escrito.")
    else:
        say(random.choice(["nyx", "byte", "echo"]), random.choice([
            "Copiado. Sigamos con la misión.", "Anotado. Cuando quieras, elige un nivel del menú.",
            "Tengo el canal abierto; dime `pista`, `siguiente` o `puntos` y te respondo.", "Recibido, recluta."]))
    if ment and out:
        out[0] = (ment, out[0][1]); seen = {ment}; keep = [out[0]]
        for k, m in out[1:]:
            if k not in seen: keep.append((k, m)); seen.add(k)
        out = keep
    return out


# ───────── Campañas por personaje: cada camino tiene su propia historia, actos y misiones (sin bloqueos) ─────────
ORG = {"white": "Policía Cibernética · Unidad SOMBRA", "black": "Equipo Rojo SOMBRA (atacante contratado)", "gray": "Red Gris SOMBRA (investigador independiente)"}

PROLOGUES = {
 "white": ["GrowthHacking 3.0 Academy · Nodo Zero · Parrot OS.",
           "Has ingresado como agente en prácticas de la Unidad de Policía Cibernética. Tu equipo se llama SOMBRA: investiga delitos digitales con orden judicial y cadena de custodia.",
           "Nyx es tu comisaria y te asigna los casos. Byte piensa como los delincuentes para adelantarse a ellos; Echo analiza las evidencias.",
           "Todo se hace en laboratorio, con autorización y dentro de la ley. Tu equipo te escribirá desde [C]."],
 "black": ["GrowthHacking 3.0 Academy · Nodo Zero · Parrot OS.",
           "Tu pasado en la zona oscura llamó la atención de GrowthHacking 3.0 Academy. Ahora eres operador del Equipo Rojo SOMBRA: atacas, pero solo con contrato firmado, alcance y reglas.",
           "Byte es tu jefe de equipo: te enseña a romper para que otros aprendan a defender. Nyx vigila que todo sea legal y Echo documenta las pruebas.",
           "Sin permiso no hay misión, y cada intrusión termina en un informe para el cliente. Tu equipo te escribirá desde [C]."],
 "gray": ["GrowthHacking 3.0 Academy · Nodo Zero · Parrot OS.",
          "Eres investigador independiente: no respondes ante nadie y por eso ves lo que otros no miran. Echo te enlaza con la Red de Divulgación Responsable y con programas de recompensas.",
          "Cada hallazgo en la zona gris plantea la misma pregunta: ¿a quién se lo cuentas y cuándo? Nyx te recuerda la ley, Byte te enseña el ataque y tú decides el reporte.",
          "Trabajas en laboratorio y sobre objetivos que te dan permiso. Tu equipo te escribirá desde [C]."],
}
_INTRO = {"white": ("Caso {n}/{N} de la Unidad de Policía Cibernética: «{t}».", "Diligencias de la comisaría: {temas}. Todo con orden judicial y cadena de custodia."),
          "black": ("Contrato {n}/{N} del Equipo Rojo: «{t}».", "Alcance firmado: {temas}. Atacas dentro de las reglas y entregas informe al cliente."),
          "gray": ("Expediente {n}/{N} de la Red Gris: «{t}».", "Material para investigar: {temas}. Decide qué reportas, a quién y cuándo.")}
_OUTRO = {"white": ("Caso cerrado: el informe pasa al juzgado con la evidencia intacta.", "Nyx firma el expediente. Ya hay otro caso sobre la mesa."),
          "black": ("Contrato cumplido: informe entregado y el cliente ya parchó sus fallos.", "Byte choca los puños. Siguiente contrato."),
          "gray": ("Hallazgo reportado de forma responsable: el fallo se corrige y tu nombre queda en los agradecimientos.", "Echo ya tiene otra pista para ti.")}
_FINAL = {"white": "Se cierra el último caso: la Unidad de Policía Cibernética te asciende a agente titular.",
          "black": "Último contrato entregado: el Equipo Rojo te nombra jefe de operaciones.",
          "gray": "Último expediente cerrado: la Red de Divulgación te reconoce como investigador de confianza."}

def acts_for(char, path, modname):
    """Actos de la campaña del personaje: trozos de 10 misiones de SU camino. modname(level_id) → nombre del módulo."""
    chunks = [path[i:i + 10] for i in range(0, len(path), 10)]; N = len(chunks); out = []
    for n, ch in enumerate(chunks, 1):
        mods = []
        for i in ch:
            m = modname(i)
            if m not in mods: mods.append(m)
        title = " / ".join(mods[:2]); title = title if len(title) <= 40 else (mods[0] if len(mods[0]) <= 40 else mods[0][:39] + "…")
        a, b = _INTRO[char]; temas = ", ".join(x.lower() for x in mods[:4])
        outro = list(_OUTRO[char]) + ([_FINAL[char]] if n == N else [])
        out.append({"title": title, "intro": [a.format(n=n, N=N, t=title), b.format(temas=temas)], "outro": outro})
    return out
