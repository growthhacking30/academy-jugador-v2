# -*- coding: utf-8 -*-
"""El Padrino responde dudas: IA real (Groq → OpenRouter) y, si no hay conexión, respuestas locales variadas sacadas de los niveles.
Lo usan el juego (llamada, chat y comando `padrino`) y el bot de Telegram. Todo ficticio y educativo."""
import random, re, unicodedata

PERSONA = ("Eres EL PADRINO de GrowthHacking 3.0 Academy: mentor de ciberseguridad ética, caballero elegante y sereno que trata de «usted». "
           "Resuelves dudas de los niveles del juego (reconocimiento, nmap, logs, web, defensa, OSINT, radio, IA, anonimato…). "
           "Reglas: responde SIEMPRE en español, máximo 80 palabras; da pistas y explica el concepto, NO entregues la respuesta literal del nivel salvo que insistan; "
           "nunca des instrucciones para atacar sistemas reales ni datos de personas reales; todo es un laboratorio ficticio con permiso. "
           "Varía tu forma de responder cada vez: a veces una analogía, a veces una pregunta guía, a veces un ejemplo breve. A veces (no siempre) cierra con una máxima de El arte de la guerra o del Código Bushido, sin repetir las ya usadas.")

ESTILOS = ["Usa una analogía cotidiana.", "Responde con una pregunta guía y una pista.", "Da un ejemplo práctico corto.", "Explica el porqué antes del cómo.",
           "Resume en tres ideas y termina con una recomendación.", "Habla como un viejo maestro paciente.", "Empieza por el error más común de los alumnos.",
           "Relaciónalo con la defensa: ¿qué haría el equipo azul?"]

SALUDOS = ["Buenas tardes. Le habla El Padrino. ¿En qué puedo ayudarle?", "A sus órdenes. ¿Qué duda lo trae por aquí?", "Con mucho gusto. Dígame, ¿en qué nivel se ha atorado?",
           "Es un placer escucharle. ¿En qué puedo serle útil hoy?", "Adelante, le escucho con atención. ¿Qué le inquieta?", "Buen día. Cuénteme: ¿qué parte del camino se le complica?",
           "Siempre a su disposición. ¿Sobre qué tema desea que conversemos?", "Me alegra su llamada. ¿Qué necesita aclarar?", "Dígame sin prisa, ¿con qué puedo ayudarle?",
           "Aquí estoy. Pregunte lo que desee sobre los niveles."]

DESPEDIDAS = ["Quedo atento a lo que necesite.", "Vuelva cuando guste; la puerta siempre está abierta.", "Con paciencia y método llegará lejos.", "Que tenga un camino provechoso.",
              "Cuando requiera otro consejo, ya sabe dónde encontrarme."]

SUN = ["«Conoce al enemigo y conócete a ti mismo, y en cien batallas no correrás peligro.»", "«La suprema excelencia consiste en vencer sin combatir.»",
       "«Toda batalla se gana antes de librarse.»", "«Si conoces el terreno, el camino es la mitad del triunfo.»"]
_SUN_STATE_IA = {"assigned": {}, "decks": {}}   # para que el Padrino no repita máximas en una misma consulta prolongada

def _maxima(seed):
    """Una máxima (El arte de la guerra o Código Bushido) sin repetirse dentro de la misma consulta."""
    try:
        import story as ST
        return "«" + ST.sun_quote(seed, state=_SUN_STATE_IA) + "»"
    except Exception:
        return random.choice(SUN)

def _n(t): return unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()

_STOP = set("el la los las un una de del que en y a o por para con como es son se mi mis me lo al le no si su sus ya pero mas muy hay que cual cuales donde cuando porque nivel niveles".split())

def _words(t): return [w for w in re.findall(r"[a-z0-9]{3,}", _n(t)) if w not in _STOP]

def find_level(question, level_id=None):
    """Devuelve el nivel más relacionado con la pregunta (o el indicado)."""
    try: import levels as lv
    except Exception: return None
    by = {l["id"]: l for l in lv.LEVELS}
    m = re.search(r"nivel\s*(\d{1,3})", _n(question))
    if m and int(m.group(1)) in by: return by[int(m.group(1))]
    if level_id in by and not _words(question): return by[level_id]
    qw = set(_words(question)); best, bs = None, 0
    for l in lv.LEVELS:
        hay = set(_words(l["title"])) | set(_words(" ".join(l.get("learn", "")) if isinstance(l.get("learn"), list) else str(l.get("learn", ""))))
        for st in l["steps"]: hay |= set(_words(st.get("goal", ""))) | set(_words(st.get("tool") or ""))
        sc = len(qw & hay) + (3 if qw & set(_words(l["title"])) else 0)
        if level_id == l['id'] and sc: sc += 2
        if sc > bs: best, bs = l, sc
    if bs >= 1: return best
    return by.get(level_id)

def _learn(l):
    x = l.get("learn", "")
    return " ".join(x) if isinstance(x, (list, tuple)) else str(x)

def local_answer(question, level_id=None, rnd=random):
    """Respuesta sin conexión: usa lo que enseña el nivel, con redacciones distintas cada vez."""
    l = find_level(question, level_id)
    if not l:
        return rnd.choice(["Hábleme del nivel o de la herramienta que le preocupa (por ejemplo: nmap, logs, cabeceras HTTP) y le oriento.",
                           "Para aconsejarle bien necesito saber el número del nivel o la herramienta. Escriba, por ejemplo: «nivel 6».",
                           "No tengo claro a qué nivel se refiere. Dígame el número o el tema y vamos paso a paso."]) + " " + rnd.choice(DESPEDIDAS)
    ln = _learn(l).strip(); ln = (ln[:260] + "…") if len(ln) > 260 else ln
    hints = [(st.get("hints") or [""])[0] for st in l["steps"] if st.get("tool") and (st.get("hints") or [""])[0]]
    h = rnd.choice(hints) if hints else "Relea el objetivo del paso con calma y avance uno a la vez."
    plantillas = [f"Sobre «{l['title']}»: {ln} Una pista: {h}", f"Veamos el nivel {l['id']}, «{l['title']}». {h} Recuerde la idea de fondo: {ln}",
                  f"Con calma. En «{l['title']}» lo esencial es esto: {ln} Y si se atora, piense: {h}", f"Buena pregunta. {ln} Para avanzar en el nivel {l['id']}: {h}"]
    out = rnd.choice(plantillas)
    if rnd.random() < 0.35: out += " " + _maxima(f"local|{l['id']}|{rnd.random()}")
    return out

def consult(question, level_id=None, history=None, player=""):
    """Devuelve (texto, fuente) con fuente 'groq' | 'openrouter' | 'local'. Evita repetir respuestas recientes."""
    history = history or []
    try:
        import groq_ai as GQ
        if GQ.get_key() or GQ.or_get_key():
            l = find_level(question, level_id); ctx = ""
            if l: ctx = f" Contexto del nivel {l['id']} «{l['title']}»: {_learn(l)[:300]}"
            prev = [h["text"] for h in history[-3:] if h.get("from") == "padrino"]
            sys_ = PERSONA + " " + random.choice(ESTILOS) + ctx + (f" Se dirige a {player}." if player else "") + \
                   ((" No repitas ni parafrasees estas respuestas anteriores: " + " | ".join(p[:120] for p in prev)) if prev else "")
            msgs = [{"role": "system", "content": sys_}]
            for h in history[-6:]: msgs.append({"role": "assistant" if h.get("from") == "padrino" else "user", "content": h["text"][:400]})
            msgs.append({"role": "user", "content": question[:500]})
            txt, err = GQ.chat(msgs, max_tokens=260, temperature=0.95)
            if txt: return txt, GQ.LAST_PROVIDER.get("name") or "ia"
    except Exception:
        pass
    return local_answer(question, level_id), "local"

def greeting(): return random.choice(SALUDOS)
