# -*- coding: utf-8 -*-
"""Convierte cifras a palabras en español para que las voces las lean bien (4,800 → «cuatro mil ochocientos»).
Solo librería estándar. Uso:  from numeros import hablar;  hablar("Un cargo de $4,800 al +00 555 0192")"""
import re

_U = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece", "catorce", "quince",
      "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés", "veinticuatro", "veinticinco",
      "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
_D = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}
_C = {1: "ciento", 2: "doscientos", 3: "trescientos", 4: "cuatrocientos", 5: "quinientos", 6: "seiscientos", 7: "setecientos", 8: "ochocientos", 9: "novecientos"}

def _menos_mil(n, apocope=False):
    """0 < n < 1000. apocope=True → «un» / «veintiún» (delante de mil o millones)."""
    if n == 100: return "cien"
    out = []
    if n >= 100: out.append(_C[n // 100]); n %= 100
    if n:
        if n < 30: w = _U[n]
        else:
            w = _D[n // 10]
            if n % 10: w += " y " + _U[n % 10]
        if apocope:
            if w.endswith("veintiuno"): w = w[:-9] + "veintiún"
            elif w.endswith("uno"): w = w[:-3] + "un"
        out.append(w)
    return " ".join(out)

def num(n):
    """Entero (0 ≤ n < 10^18) en palabras, escala larga: mil millones, billón…"""
    if n < 0: return "menos " + num(-n)
    if n == 0: return "cero"
    partes = []
    for base, sing, plu in ((10 ** 18, "un trillón", "trillones"), (10 ** 12, "un billón", "billones"), (10 ** 6, "un millón", "millones")):
        q, n = divmod(n, base)
        if q: partes.append(sing if q == 1 else f"{num_ap(q)} {plu}")
    q, n = divmod(n, 1000)
    if q: partes.append("mil" if q == 1 else f"{_menos_mil(q, True)} mil")
    if n: partes.append(_menos_mil(n))
    return " ".join(partes)

def num_ap(n):
    """Como num() pero con «un/veintiún» al final (antes de «millones», «mil millones»…)."""
    s = num(n)
    if s.endswith("uno"): s = s[:-3] + ("ún" if s.endswith("veintiuno") else "un"); s = s.replace("veintiún", "veintiún")
    return s.replace("veintiún", "veintiún")

def _digitos(s): return " ".join(_U[int(c)] for c in s if c.isdigit())

_RE_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_RE_TEL = re.compile(r"(?<![\w.,])\+?\d{2,}(?:[ \-]\d{2,})+(?![\w])")
_RE_MONEY = re.compile(r"\$\s?(\d[\d.,]*\d|\d)(?:\s+pesos)?")
_RE_PCT = re.compile(r"(\d[\d.,]*\d|\d)\s?%")
_RE_MILES = re.compile(r"(?<![\w.,])\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?(?![\w.,]?\d)")   # 12.000 · 4,800 · 1.234,56
_RE_DEC = re.compile(r"(?<![\w.,])\d+[.,]\d+(?![\w])")
_RE_LETRADIG = re.compile(r"(?<=[A-Za-zÁÉÍÓÚáéíóúñÑ])\d+")
_RE_INT = re.compile(r"(?<![\w.,])\d+(?![\w])")

def _partir(txt):
    """Separa «12.000», «4,800», «1.234,56», «12,5», «3.14» en (entero, decimales|None). Un separador seguido de
    exactamente 3 dígitos (y precedido de 1-3) es de miles; el último separador distinto es el decimal."""
    seps = [c for c in txt if c in ".,"]
    if not seps: return int(txt), None
    last = max(txt.rfind("."), txt.rfind(","))
    cola = txt[last + 1:]
    miles_ultimo = len(cola) == 3 and (len(set(seps)) == 1) and (len(seps) > 1 or len(txt[:last]) <= 3)
    if miles_ultimo: return int(re.sub(r"[.,]", "", txt)), None
    return int(re.sub(r"[.,]", "", txt[:last]) or 0), cola

def _decimal(txt, ap=False):
    e, d = _partir(txt)
    if d is None: return num_ap(e) if ap else num(e)
    sep = "coma" if txt[max(txt.rfind("."), txt.rfind(","))] == "," else "punto"
    return f"{num(e)} {sep} {_digitos(d)}"

def _dinero(m):
    n, d = _partir(m.group(1)); d = d or ""
    w = ("un peso" if n == 1 else f"{num_ap(n)} {'de ' if n and n % 1000000 == 0 else ''}pesos")
    if d and int(d.ljust(2, "0")[:2]): w += f" con {num(int(d.ljust(2, '0')[:2]))} centavos"
    return w

def _seguido_de_palabra(m): return bool(re.match(r" +[a-záéíóúñ]", m.string[m.end():m.end() + 3]))

_RE_EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U00002190-\U000021FF"
    "\U00002B00-\U00002BFF\U0000FE0F\U0000200D]+"
)

def _sin_emoji(t):
    """Quita emoji y símbolos decorativos: dichos tal cual a un motor de voz suenan como ruido o pitidos."""
    return re.sub(r"[ \t]{2,}", " ", _RE_EMOJI.sub(" ", t)).strip()

def hablar(texto):
    """Reescribe cifras, teléfonos, IPs, dinero y porcentajes como se dicen en voz alta, y quita emoji (suenan como ruido en TTS)."""
    t = _sin_emoji(texto)
    t = _RE_IP.sub(lambda m: " punto ".join(num(int(x)) for x in m.group(0).split(".")), t)
    t = _RE_TEL.sub(lambda m: ", ".join(_digitos(g) for g in re.split(r"[ \-]", m.group(0))), t)
    t = _RE_MONEY.sub(_dinero, t)
    t = _RE_PCT.sub(lambda m: _decimal(m.group(1)) + " por ciento", t)
    t = _RE_MILES.sub(lambda m: _decimal(m.group(0), _seguido_de_palabra(m)), t)
    t = _RE_DEC.sub(lambda m: _decimal(m.group(0)), t)
    t = _RE_LETRADIG.sub(lambda m: " " + _digitos(m.group(0)), t)
    def entero(m):
        s = m.group(0)
        if len(s) > 1 and s[0] == "0": return _digitos(s)                       # 0192, 007 → dígito a dígito
        if len(s) == 6 and not s.endswith("000"): return _digitos(s[:3]) + ", " + _digitos(s[3:])   # códigos de verificación
        if int(s) >= 10 ** 18: return _digitos(s)
        return num_ap(int(s)) if _seguido_de_palabra(m) else num(int(s))
    return _RE_INT.sub(entero, t)

if __name__ == "__main__":
    for x in ("4,800 pesos", "12.000", "$12.000 pesos", "1.234.567", "1.234,56", "12,5", "$12,800.50", "1.5 millones", "21 años", "31,000", "1,000,000", "2,000,000,000", "100", "101", "1,021,000,000", "+00 555 0192",
              "ghost01", "$1", "$21 al mes", "$12,800.50", "1 persona", "10.13.37.5", "código de 6 dígitos", "30%", "25,000", "482913", "2026", "3,450", "0192"):
        print(f"{x:>18} → {hablar(x)}")
