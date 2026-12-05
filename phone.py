# -*- coding: utf-8 -*-
"""Teléfono simulado: llamadas, SMS y sonidos (generados con la librería estándar). Todo ficticio y con fin educativo."""
import math, os, random, struct, wave
from levels import BADGE_ICON

BADGE_ICON.update({"simulacro1": "📵", "antiestafa": "🛡", "maquina1": "🖥", "maquinas5": "🏴"})

# ── sonidos ──
def _tone(f, ms, vol=0.45, rate=22050, decay=True):
    n = int(rate * ms / 1000); out = []
    for i in range(n):
        env = (1 - i / n) ** 1.5 if decay else min(1, i / 200, (n - i) / 200)
        out.append(int(32767 * vol * env * math.sin(2 * math.pi * f * i / rate)))
    return out

def _square(f, ms, vol=0.4, rate=22050, decay=True):
    """Como _tone() pero con onda cuadrada: timbre más digital/áspero, para blips de «hackeo»."""
    n = int(rate * ms / 1000); out = []
    for i in range(n):
        env = (1 - i / n) ** 1.5 if decay else min(1, i / 200, (n - i) / 200)
        out.append(int(32767 * vol * env * (1 if math.sin(2 * math.pi * f * i / rate) > 0 else -1)))
    return out

def _click(ms=16, vol=0.18, rate=22050):
    """Ruido corto con caída rápida: un «clic» de tecla suelto, no un tono."""
    n = int(rate * ms / 1000)
    return [int(32767 * vol * random.uniform(-1, 1) * math.exp(-6.0 * i / n)) for i in range(n)]

def _silence(ms, rate=22050): return [0] * int(rate * ms / 1000)

def _mix(a, b): return [int((x + y) / 2) if x and y else x + y for x, y in zip(a, b)]

def _save(path, samples, rate=22050):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, s))) for s in samples))

def ensure_sounds(folder):
    """Crea ring, sms, msg, boot, hangup, win, badge y fail (.wav) si no existen."""
    files = {}
    ring = []
    for _ in range(2): ring += _mix(_tone(440, 400, decay=False), _tone(480, 400, decay=False)) + _silence(180)
    files["ring.wav"] = ring + _silence(1800)
    files["sms.wav"] = _tone(1320, 90) + _silence(60) + _tone(1760, 140)
    files["msg.wav"] = _tone(880, 70, 0.3)
    boot = []                                                             # escalera de blips digitales, no un arpegio musical
    for f in (520, 650, 780, 980, 1180, 1400, 1650, 1900): boot += _square(f, 55, 0.22) + _silence(16)
    boot += _click(14, 0.16) + _silence(40) + _click(14, 0.16) + _silence(110)    # un par de «teclazos» sueltos
    boot += _square(1760, 90, 0.35, decay=False) + _silence(30) + _square(2349, 140, 0.38, decay=False) + _silence(260)   # remate seco, sin acorde
    files["boot.wav"] = boot
    files["win.wav"] = (_tone(523, 110, 0.45) + _tone(659, 110, 0.45) + _tone(784, 110, 0.45) + _tone(1047, 140, 0.45)
                        + _mix(_mix(_tone(523, 700, 0.5), _tone(659, 700, 0.5)), _mix(_tone(784, 700, 0.5), _tone(1047, 700, 0.5))))
    files["badge.wav"] = (_tone(1047, 90, 0.4) + _tone(1319, 90, 0.4) + _tone(1568, 90, 0.4) + _tone(2093, 90, 0.4)
                          + _silence(40) + _mix(_tone(1568, 500, 0.4), _tone(2093, 500, 0.4)))
    files["fail.wav"] = _tone(196, 160, 0.5, decay=False) + _silence(30) + _tone(147, 340, 0.5)
    files["hangup.wav"] = _tone(660, 120) + _tone(520, 120) + _tone(390, 220)
    for name, s in files.items():
        p = os.path.join(folder, name)
        if not os.path.exists(p):
            try: _save(p, s)
            except Exception: pass

# ── llamadas ──
# step: {"say": texto, "opts": [(etiqueta, correcta, comentario)]}  (opts opcional)
CALLS = [
    dict(id="banco", kind="scam", who="BANCO-DEMO · Seguridad", number="+00 555 0192", steps=[
        dict(say="Buenos días. Le llamamos del departamento de seguridad de BancoDemo. Detectamos un cargo de 4,800 pesos que no parece suyo."),
        dict(say="Para cancelarlo necesito que me confirme el código de seis dígitos que acaba de llegarle por SMS.", opts=[
            ("Dárselo, suena urgente", False, "Error: ese código autoriza el movimiento. Ningún banco legítimo lo pide por teléfono."),
            ("Colgar y llamar yo al número oficial de mi tarjeta", True, "Correcto: cuelgas y marcas tú el número impreso en la tarjeta."),
            ("Pedirle que se identifique y me llame de vuelta", False, "Mejor que dárselo, pero el estafador puede mentir. Lo más seguro es colgar y llamar tú.")])],
         learn="Vishing: la urgencia y el miedo buscan que actúes sin pensar. Un código de verificación NUNCA se comparte."),
    dict(id="soporte", kind="scam", who="Soporte técnico", number="+00 555 0147", steps=[
        dict(say="Hola, le habla soporte técnico. Su computadora está enviando virus a internet y la vamos a desconectar."),
        dict(say="Instale esta aplicación de control remoto para que yo la repare ahora mismo.", opts=[
            ("Instalar la aplicación", False, "Error: darías control total de tu equipo a un desconocido."),
            ("Colgar: el soporte no llama por iniciativa propia", True, "Correcto: las empresas no te llaman para decirte que tienes virus."),
            ("Darle mi contraseña para que revise", False, "Error: nunca entregues contraseñas.")])],
         learn="El soporte técnico legítimo no te llama sin que lo pidas. Control remoto = acceso total."),
    dict(id="familiar", kind="scam", who="Número desconocido", number="+00 555 0166", steps=[
        dict(say="¡Hola, soy yo! Tuve un accidente y estoy muy asustado… Necesito que me transfieras 12,000 ahora mismo. No le digas a nadie."),
        dict(say="Por favor, es urgente, no tengo tiempo de explicar. La voz se oye rara porque me duele la cara.", opts=[
            ("Transferir de inmediato", False, "Error: puede ser una voz clonada con IA. La urgencia y el secreto son las alarmas."),
            ("Colgar y llamar al número que ya tengo de esa persona", True, "Correcto: verifica por un canal que tú controles."),
            ("Preguntar la palabra clave que acordamos en la familia", True, "Muy bien: una palabra acordada de antemano desmonta la voz clonada.")])],
         learn="Las voces se pueden clonar. Acordad una palabra clave familiar y verifica siempre por otro canal."),
    dict(id="premio", kind="scam", who="Promociones", number="+00 555 0121", steps=[
        dict(say="¡Felicidades! Ganó un viaje todo pagado. Solo debe cubrir los gastos de envío del premio."),
        dict(say="Compre tarjetas regalo por 3,000 y léame los códigos para registrar su premio.", opts=[
            ("Comprar las tarjetas y leerle los códigos", False, "Error: las tarjetas regalo son irreversibles, por eso las piden."),
            ("Colgar: un premio real nunca pide pagar antes", True, "Correcto: si hay que pagar para cobrar, es estafa."),
            ("Pedirle su dirección y su nombre completo", False, "No des tus datos ni sigas la conversación: cuelga.")])],
         learn="Si te piden pagar para recibir un premio, es una estafa. Las tarjetas regalo son su método favorito."),
    dict(id="nyx", kind="team", who="Nyx · Equipo SOMBRA", number="línea cifrada", steps=[
        dict(say="Recluta, soy Nyx. Te llamo por línea cifrada: Echo vio tráfico raro en ghost01."),
        dict(say="No hace falta que hagas nada ahora. Sigue con la misión y revisa los mensajes del equipo."),
    ], learn="Mantén abierto el canal con tu equipo: la coordinación vale tanto como la técnica."),
    dict(id="byte", kind="team", who="Byte · Red Team", number="línea cifrada", steps=[
        dict(say="Soy Byte. Si fueras el atacante, ¿por dónde entrarías? Piénsalo antes de seguir."),
        dict(say="Cuando lo tengas claro, ese mismo punto es el que debes proteger."),
    ], learn="Pensar como el atacante, para defender."),
    dict(id="echo", kind="team", who="Echo · Analista", number="línea cifrada", steps=[
        dict(say="Aquí Echo. Anota fuentes y horas de todo lo que encuentres: la evidencia sin contexto no sirve."),
        dict(say="Y recuerda: ante una duda, verifica por un segundo canal."),
    ], learn="Documentar y verificar son dos hábitos de analista."),
]

# ── SMS ──
SMS = [
    dict(id="banco_sms", kind="scam", frm="BANCO-DEMO", text="Su cuenta será bloqueada hoy. Verifique sus datos en http://banco-demo-seguro.example/acceso", opts=[
        ("Abrir el enlace y verificar", False, "Error: el dominio no es el del banco. Es phishing por SMS (smishing)."),
        ("Borrarlo y reportarlo como spam", True, "Correcto: no se hace clic y se reporta."),
        ("Llamar al banco con el número de mi tarjeta", True, "Correcto: verificas por el canal oficial.")],
         learn="Smishing: un enlace con prisa y un dominio raro. Verifica siempre por el canal oficial."),
    dict(id="paquete", kind="scam", frm="ENVIOS-RAPIDOS", text="Su paquete no pudo entregarse. Reprograme y pague 12 de aduana: http://envios-rapidos-demo.example/pago", opts=[
        ("Pagar los 12, es poco dinero", False, "Error: el pago pequeño es el gancho; piden también los datos de tu tarjeta."),
        ("Ignorarlo y revisar el envío en la app oficial de la tienda", True, "Correcto: consulta el estado en el sitio oficial."),
        ("Responder con mi dirección", False, "No respondas: confirmas que tu número está activo.")],
         learn="Las estafas de paquetería piden un pago pequeño para robar tus datos de tarjeta."),
    dict(id="mama", kind="scam", frm="+00 555 0188", text="Hola mamá, cambié de número, guárdalo. ¿Me haces un pago urgente? Te explico luego.", opts=[
        ("Hacer el pago, es mi hijo", False, "Error: el cambio de número + urgencia es una estafa habitual."),
        ("Llamar al número anterior de esa persona", True, "Correcto: verificas con el contacto que ya conocías."),
        ("Pedirle una llamada o una nota de voz", True, "Bien: pedir una llamada ayuda, aunque las voces se pueden clonar. Lo ideal es verificar por el número antiguo.")],
         learn="«Cambié de número» + «pago urgente» = estafa. Verifica por el número antiguo."),
    dict(id="codigo", kind="scam", frm="TU-APP", text="482913 es tu código de verificación. No lo compartas con nadie.", opts=[
        ("Si alguien me lo pide por teléfono, dárselo", False, "Error: quien te lo pide está entrando a tu cuenta."),
        ("No compartirlo nunca, ni con «soporte»", True, "Correcto: ese código es tu llave."),
        ("Reenviarlo a quien dice ser de mi banco", False, "Error: es justo lo que buscan.")],
         learn="Los códigos de un solo uso son personales e intransferibles."),
    dict(id="trabajo", kind="scam", frm="+00 555 0133", text="Gana 3,000 diarios desde casa. Escribe a este número y paga 200 por tu kit de inicio.", opts=[
        ("Pagar 200, es poco", False, "Error: pedir dinero por adelantado en una oferta de trabajo es la señal clásica."),
        ("Ignorar y bloquear el número", True, "Correcto: ninguna oferta legítima cobra por empezar."),
        ("Pedir más información por escrito", False, "No des pie: cuanto más hablas, más te presionan.")],
         learn="Un empleo que cobra por empezar no es un empleo."),
    dict(id="t_nyx", kind="team", frm="Nyx", text="Reunión del equipo SOMBRA a las 21:00 en el canal. Trae tu reporte de hoy.", opts=[], learn=""),
    dict(id="t_byte", kind="team", frm="Byte", text="Encontré algo curioso en un subdominio viejo. Mañana te cuento.", opts=[], learn=""),
    dict(id="t_echo", kind="team", frm="Echo", text="Recuerda: ni al equipo se le comparten códigos ni contraseñas por mensaje.", opts=[], learn=""),
]

# ── contenido más realista: voz natural, 3 pasos, cifras y varias trampas por llamada ──
def _call(id_, who, number, steps, learn): return dict(id=id_, kind="scam", who=who, number=number, steps=steps, learn=learn)
def _o(txt, ok, fb): return (txt, ok, fb)

CALLS += [
    _call("luz", "LuzNorte · Cobranza", "+00 555 0201", [
        dict(say="Buenas tardes, eh... le habla Ramírez, del departamento de cobranza de LuzNorte. Mire, tenemos un adeudo en su servicio por $3,450 pesos."),
        dict(say="Es que el sistema ya lo marca en rojo. Si no se regulariza hoy antes de las 5, mi compañero pasa a cortar la luz. Yo se lo puedo cobrar ahorita, aquí por teléfono.", opts=[
            _o("Pagar con tarjeta por teléfono para evitar el corte", False, "Error: nadie legítimo cobra por llamada ni amenaza con un corte «hoy mismo»."),
            _o("Decir que reviso mi recibo y llamo al número oficial impreso en él", True, "Correcto: el recibo trae el número verdadero y el saldo real."),
            _o("Pedirle su nombre y número de empleado", False, "Pueden inventarlos al momento. Verifica tú por el canal oficial.")]),
        dict(say="Oiga, no se complique. Deme los dieciséis dígitos de la tarjeta y el código de atrás, y en un minuto queda todo arreglado.", opts=[
            _o("Dárselos, no quiero que me corten la luz", False, "Acabas de entregar tu tarjeta completa. Corta y llama al banco para bloquearla."),
            _o("Colgar", True, "Colgar siempre es válido. Y si ya diste datos, bloquea la tarjeta de inmediato.")])],
        "Cobro por teléfono + corte «hoy mismo» + pedir la tarjeta completa = fraude. Verifica en el recibo y en la app oficial."),
    _call("hacienda", "Servicio de Impuestos · Demanda", "+00 555 0233", [
        dict(say="Este es un aviso del Servicio de Impuestos. Se ha detectado una inconsistencia en su declaración por 12,800 pesos y existe una demanda en su contra."),
        dict(say="Para evitar el embargo debe liquidar hoy mismo. Le voy a transferir con el licenciado Salinas, no cuelgue, por favor."),
        dict(say="Mire, licenciado Salinas al habla. Puedo hacer un descuento del 40% si paga ahora con tarjetas de regalo de una tienda. Tome nota del procedimiento.", opts=[
            _o("Comprar las tarjetas de regalo y darle los códigos", False, "Error: ninguna autoridad cobra con tarjetas de regalo. Es la forma favorita de los estafadores."),
            _o("Colgar y consultar mi situación en el portal oficial", True, "Correcto: los avisos reales llegan por buzón oficial y se consultan en el portal."),
            _o("Pedir que me mande el aviso por escrito", False, "Pueden falsificarlo. Entra tú al portal oficial.")])],
        "Amenaza de demanda + descuento si pagas ya + tarjetas de regalo: ninguna autoridad cobra así."),
    _call("accidente", "Número desconocido", "+00 555 0245", [
        dict(say="¿Bueno? ¿Hablo con el familiar de Daniel? Le llamo del hospital general, hubo un accidente, él está estable pero necesitamos autorización."),
        dict(say="Necesitamos un anticipo de 25,000 pesos para ingresarlo a quirófano. Por favor, hágalo por transferencia ahorita, cada minuto cuenta."),
        dict(say="Señor, no le puedo pasar con él, está en estudios. Solo dígame: ¿hace la transferencia, sí o no?", opts=[
            _o("Hacer la transferencia de inmediato", False, "Error: la urgencia y el miedo apagan el pensamiento crítico. Verifica antes de enviar dinero."),
            _o("Colgar y llamar directamente a Daniel y a otro familiar", True, "Correcto: comprueba con la persona y con alguien más antes de mover dinero."),
            _o("Pedir el nombre del hospital y llamar al número oficial del hospital", True, "Muy bien: verificas por un canal que tú buscas, no el que te dan.")])],
        "El «familiar en apuros» presiona con tiempo. Cuelga, llama a la persona y a otro familiar."),
    _call("repartidor", "Repartidor · Entrega", "+00 555 0252", [
        dict(say="Hola, buenas, soy el repartidor. Estoy afuera de la dirección y no encuentro el domicilio. ¿Me confirma su calle y número?"),
        dict(say="Ah, ya veo. Mire, el sistema me pide un código de seis números que le acaba de llegar por mensaje. Me lo da y le dejo el paquete.", opts=[
            _o("Dárselo, así recibo mi paquete", False, "Error: ese código puede ser de tu banco o de tu cuenta. Nunca se comparte."),
            _o("Decirle que bajo yo a recibirlo, sin dar ningún código", True, "Correcto: una entrega real no necesita códigos de tus cuentas."),
            _o("Preguntar de qué empresa es y colgar", True, "Bien: quien se identifica mal o evade, no es repartidor.")])],
        "Los repartidores falsos buscan que les pases el código de verificación que acaba de llegar a tu móvil."),
    _call("inversion", "Asesor de Inversiones", "+00 555 0267", [
        dict(say="Buenas tardes. Le llamo de una plataforma de inversión. Tenemos un grupo cerrado que está generando 30% mensual con criptomonedas, garantizado."),
        dict(say="Solo quedan tres lugares. Con 5,000 pesos hoy, el mes que viene tiene 6,500. Mi cliente de ayer ya retiró el doble, le mando capturas por WhatsApp.", opts=[
            _o("Invertir 5,000 antes de que se acaben los lugares", False, "Error: rendimiento alto «garantizado» + prisa + lugares limitados son banderas rojas de una estafa piramidal."),
            _o("Rechazar: nadie garantiza 30% mensual", True, "Correcto: una ganancia garantizada y muy alta no existe."),
            _o("Pedir el sitio y revisar si está registrado ante la autoridad financiera", True, "Muy bien: verificar el registro oficial es el paso correcto.")])],
        "Ganancias garantizadas, escasez artificial y capturas de «clientes» = fraude de inversión."),
    _call("amigo", "Contacto «Luis (trabajo)»", "+00 555 0278", [
        dict(say="Oye, qué onda, perdona la molestia, soy Luis. Mira, me llegó por error un código de seis números a mi cel, creo que era tuyo, ¿me lo pasas?"),
        dict(say="Es que estoy intentando entrar a mi cuenta y se mezcló con tu número. Anda, pásamelo rápido, no tardo.", opts=[
            _o("Pasárselo, es un compañero", False, "Error: pedir «un código que te llegó por error» es la forma de robar tu WhatsApp o tu cuenta."),
            _o("Decirle que lo llamo yo a su número de siempre", True, "Correcto: cuando dudes, llama tú al contacto por su número original."),
            _o("Colgar y avisar a Luis por otro medio", True, "Perfecto: puede que le hayan robado la cuenta.")])],
        "Un amigo que pide un código «por error» probablemente tiene la cuenta secuestrada. Verifica por otro canal."),
    _call("empleo", "Reclutamiento · RH", "+00 555 0289", [
        dict(say="Buenas tardes. Vimos su perfil y está preseleccionado para un puesto de atención en casa, 18,500 al mes y prestaciones."),
        dict(say="Solo necesitamos depositar un anticipo de uniforme y capacitación por 1,500 pesos, se le reembolsa en su primera quincena.", opts=[
            _o("Depositar los 1,500 para asegurar el puesto", False, "Error: un empleo legítimo no cobra por contratarte."),
            _o("Decir que no y bloquear el número", True, "Correcto: ninguna empresa seria te cobra por trabajar."),
            _o("Pedir la dirección de la oficina para ir en persona", True, "Bien: una empresa real tiene dirección y proceso presencial; si evaden, es fraude.")])],
        "Un empleo que cobra por empezar no es un empleo."),
]

def _sms(id_, frm, text, opts, learn): return dict(id=id_, kind="scam", frm=frm, text=text, opts=opts, learn=learn)
SMS += [
    _sms("luz_sms", "LUZNORTE", "{name}, su recibo vence HOY. Evite el corte: pague en http://luznorte-pagos.example/recibo", [
        _o("Pagar rápido desde el enlace", False, "Error: dominio ajeno y urgencia. Paga solo desde la app o el sitio oficial que tú escribes."),
        _o("Revisar mi recibo en la app oficial", True, "Correcto: la app oficial muestra tu saldo real."),
        _o("Borrar y reportar como spam", True, "Bien: no abres nada y lo reportas.")], "Un recibo «que vence hoy» con enlace corto es señuelo de phishing."),
    _sms("impuestos_sms", "SERVICIO-IMP", "Aviso final: tiene un saldo pendiente de 4,320. Evite embargo en http://impuestos-aclara.example/{name}", [
        _o("Entrar al enlace para aclarar", False, "Error: usan tu nombre y el miedo al embargo para robarte datos."),
        _o("Ignorarlo y entrar al portal oficial escribiendo yo la dirección", True, "Correcto: verifica por el portal oficial, no por el enlace."),
        _o("Responder STOP", False, "Responder confirma que tu número está activo.")], "Las autoridades no avisan embargos por SMS con enlaces."),
    _sms("paquete2", "DHL-DEMO", "No pudimos entregar su envío. Reprograme y pague 28.50 de envío: http://dhl-demo-reprograma.example", [
        _o("Pagar los 28.50", False, "Error: el cobro pequeño es el gancho para capturar tu tarjeta."),
        _o("Revisar el número de guía en la web oficial", True, "Correcto: consulta tu guía en el sitio real."),
        _o("Borrar el mensaje", True, "Bien: si esperabas un paquete, verifícalo por la tienda.")], "Los cobros pequeños de paquetería son un gancho para tu tarjeta."),
    _sms("tarjeta_sms", "BANCO-DEMO", "Compra de $8,999 en TIENDA-ONLINE no reconocida. Si no fuiste tú responde SI o llama al +00 555 0911.", [
        _o("Llamar al número del mensaje", False, "Error: ese número es del estafador. Llama al que viene en tu tarjeta."),
        _o("Llamar al número impreso en mi tarjeta", True, "Correcto: el canal oficial es el que tú ya tenías."),
        _o("Responder SI", False, "Responder abre una conversación con el estafador.")], "El número que te dan en el SMS puede ser el del estafador. Usa el de tu tarjeta."),
    _sms("multa_sms", "TRANSITO-DEMO", "Tiene una multa sin pagar de $1,150 con recargos. Pague con 30% de descuento hoy: http://transito-multas.example/pagar", [
        _o("Pagar con descuento", False, "Error: el descuento por «pagar hoy» es la señal de la estafa."),
        _o("Consultar mi placa en el portal oficial del estado", True, "Correcto: consulta tú en el portal oficial."),
        _o("Ignorar el mensaje", True, "Bien: no tocas el enlace.")], "Multas con descuento «solo hoy» son señuelo."),
    _sms("amigo_sms", "+00 555 0291", "Hola {name}, soy yo, se me cayó el cel y perdí mis contactos. Me prestas 2,000 que mañana te los paso? Es urgente", [
        _o("Transferir, es un amigo", False, "Error: «perdí mi cel» + dinero urgente es estafa de suplantación."),
        _o("Llamar al número que ya tenía de esa persona", True, "Correcto: confirma por el canal que ya conocías."),
        _o("Pedir una videollamada corta", True, "Bien, aunque lo mejor es verificar por el número anterior.")], "Cambio de número + dinero urgente = suplantación."),
    _sms("premio2", "PROMO-DEMO", "¡Felicidades {name}! Ganaste un celular nuevo. Reclámalo en 10 min: http://promo-ganador.example", [
        _o("Reclamarlo ya", False, "Error: nadie gana un premio de un sorteo en el que no participó."),
        _o("Borrarlo: no participé en ningún sorteo", True, "Correcto: si no participaste, no ganaste."),
        _o("Compartirlo con mis amigos", False, "Eso propaga la estafa.")], "Premios sorpresa con cuenta regresiva buscan que actúes sin pensar."),
    dict(id="t_nyx2", kind="team", frm="Nyx", text="{name}, buen trabajo hoy. Descansa, mañana hay revisión del equipo a primera hora.", opts=[], learn=""),
    dict(id="t_byte2", kind="team", frm="Byte", text="Oye, ¿viste el log de ghost01? Hay un par de intentos raros a las 3 de la mañana. Dime si lo ves tú también.", opts=[], learn=""),
    dict(id="t_echo2", kind="team", frm="Echo", text="Te dejé notas del caso en el canal. Si algo no cuadra, anótalo con hora y fuente. 😉", opts=[], learn=""),
    dict(id="t_nyx3", kind="team", frm="Nyx", text="Ojo: acaban de reportar llamadas falsas de un «banco» a otros equipos. Si te llaman, cuelga y verifica.", opts=[], learn=""),
]
# ── Llamada de bienvenida de GrowthHacking 3.0: la hace El Padrino, una por personaje ──
def _padrino(hat, cam, quote):
    return dict(id=f"padrino_{hat}", kind="team", npc="padrino", voice=f"padrino_{hat}", who="El Padrino · GrowthHacking 3.0", number="línea privada", learn="", steps=[
        dict(say="{saludo}, {name}. Le habla El Padrino. Permítame darle la más cordial bienvenida a GrowthHacking 3.0, la academia donde el conocimiento se gana con disciplina y con honor."),
        dict(say=cam),
        dict(say="Quiero que sepa que no caminará solo. Yo soy el Padrino, y seré quien le ayude en cada tramo de su camino. Cuando dude, llámeme; cuando tropiece, aquí estaré para tenderle la mano."),
        dict(say=f"Como enseñó Sun Tzu en El arte de la guerra: «{quote}» Que tenga un excelente camino, {{name}}. Hasta pronto.")])
CALLS += [
    _padrino("white", "Usted ha elegido el camino del Sombrero Blanco: el del defensor autorizado. Proteger lo que otros construyen es un oficio noble. Le deseo un buen camino y el mayor de los éxitos en su proyecto.",
             "Conoce a tu enemigo y conócete a ti mismo, y en cien batallas no correrás peligro."),
    _padrino("black", "Usted ha elegido el camino del Sombrero Negro: pensar como el adversario, siempre dentro del laboratorio y con permiso, para cerrar las puertas antes de que otros las encuentren. Le deseo un buen camino y un proyecto que dé frutos.",
             "Que tu plan sea oscuro e impenetrable como la noche, y cuando te muevas, cae como el rayo."),
    _padrino("gray", "Usted ha elegido el camino del Sombrero Gris: el del investigador que transita entre dos mundos con criterio propio y ética firme. Le deseo un buen camino y que su proyecto le haga honor.",
             "La suprema excelencia no consiste en ganar cien batallas, sino en vencer al enemigo sin combatir."),
]

# ── El Padrino habla en muchos momentos: actos, hitos, rangos, ruta completa, regresos y consejos ──
PADRINO_LINES = {
    "acto": [["Mis felicitaciones, {name}. Ha concluido el acto «{acto}». Un caballero sabe reconocer el esfuerzo, y el suyo ha sido ejemplar.", "No se confíe: lo mejor aún está por venir. Descanse, afile la mente y regrese cuando esté listo. Aquí estaré."]],
    "hito": [["{name}, permítame un instante. Ya suma {n} niveles resueltos. La constancia, más que el talento, es lo que distingue a los grandes.", "Repase lo aprendido antes de avanzar: el conocimiento que no se repasa, se oxida."],
             ["Una llamada breve, {name}: {n} niveles superados. Veo disciplina en su camino y eso me complace profundamente.", "Siga con paso firme y mente serena."]],
    "rango": [["Es un honor informarle, {name}, que ha ascendido al rango de {rango}. Lo ha ganado a pulso.", "Que el título no le nuble el juicio: el verdadero profesional sigue aprendiendo cada día."]],
    "ruta": [["{name}, ha completado su ruta entera. Pocos llegan hasta aquí con honor, y estoy orgulloso de usted.", "Sus constancias y su diploma lo esperan en el perfil. Lleve lo aprendido a su proyecto y haga el bien con ello."]],
    "vuelta": [["{saludo}, {name}. Me alegra volver a saludarle; el camino lo esperaba.", "Retome donde lo dejó: un paso al día vale más que cien intenciones."]],
    "dispositivo": [["{name}, interrumpo con algo serio: su equipo lleva señales de estar comprometido, y peor, rastreado. No es una alarma menor.",
                      "Es hora de cambiar de teléfono y de chip. Vaya al simulador de celular y use la opción de cambiar de dispositivo ahora mismo.",
                      "Mientras tanto, no inicie sesión en nada sensible desde este equipo. Llámeme con la «C» si necesita que lo guíe paso a paso."]],
    "consejo": [["Un consejo de su Padrino, {name}: documente cada paso que dé. Lo que no se registra, no se puede defender ni repetir."],
                ["Permítame una enseñanza, {name}: pida siempre autorización por escrito antes de probar cualquier sistema. El honor de un profesional empieza ahí."],
                ["Escuche a su Padrino, {name}: cuando una prisa le apremie a actuar, deténgase un instante. La urgencia es el arma favorita del engaño."],
                ["Le sugiero, {name}, que enseñe a otro lo que aprendió hoy. Quien enseña, aprende dos veces."],
                ["Recuerde, {name}: la ciberseguridad no es un destino, es un hábito. Cuide sus contraseñas como cuida sus llaves."]],
    "graduacion": [["{name}, ha completado los tres caminos. Hoy no le llamo como maestro, sino como un amigo orgulloso de lo que ha logrado.",
                    "Escúcheme bien: el mundo de la ciberseguridad ha cambiado. Ya no basta con dominar la terminal y los fundamentos que aquí aprendió.",
                    "Tener las bases sólidas de ciberseguridad y saber usar la inteligencia artificial a su favor: esa es la nueva era, {name}. Quien una ambas cosas, va siempre un paso adelante.",
                    "Le he dejado un último nivel secreto, el epílogo: instalará su propio modelo de IA en su teléfono, sin internet, y construirá su primer RAG con lo aprendido. Búsquelo en el panel de niveles.",
                    "Y antes de colgar, una recomendación de su Padrino: tome el curso gratuito «Introduction to Cybersecurity» de Cisco Networking Academy, certificado y sin costo.",
                    "También hay otros caminos certificados sin pagar un centavo: Google Cybersecurity en Coursera (con ayuda financiera disponible), ISC2 Certified in Cybersecurity con examen gratuito, y TryHackMe para seguir practicando lo que aquí empezó.",
                    "Siga aprendiendo siempre, {name}. El día que deje de hacerlo, es el día que el adversario le alcanza. Ha sido un honor. Hasta pronto."]],
}
def padrino_call(kind, hat, n=0, seed=0, **ctx):
    """Llamada del Padrino para un momento concreto. Cada variante tiene su propio id (para la caché de voz)."""
    var = PADRINO_LINES[kind]; k = int(seed) % len(var)
    steps = [dict(say=t.replace("{acto}", str(ctx.get("acto", ""))).replace("{n}", str(n)).replace("{rango}", str(ctx.get("rango", "")))) for t in var[k]]
    return dict(id=f"padrino_{hat}_{kind}{k}", kind="team", npc="padrino", voice=f"padrino_{hat}_{kind}{k}", who="El Padrino · GrowthHacking 3.0", number="línea privada", learn="", steps=steps)

CALL_BY_ID = {c["id"]: c for c in CALLS}
SMS_BY_ID = {s["id"]: s for s in SMS}
SCAM_CALLS = [c["id"] for c in CALLS if c["kind"] == "scam"]; TEAM_CALLS = [c["id"] for c in CALLS if c["kind"] == "team"]
SCAM_SMS = [s["id"] for s in SMS if s["kind"] == "scam"]; TEAM_SMS = [s["id"] for s in SMS if s["kind"] == "team"]

# ── eventos de adversarios: reaccionan cuando cierras sus casos (SIRENA y CLONADOR) ──
def _c(id_, who, number, steps, learn): return dict(id=id_, kind="scam", who=who, number=number, steps=steps, learn=learn)
def _s(id_, frm, text, opts, learn): return dict(id=id_, kind="scam", frm=frm, text=text, opts=opts, learn=learn)
ADV_EVENTS = {
    119: ("call", _c("sirena1", "SIRENA · Operadora falsa", "número oculto", [
        dict(say="Buenas tardes, le llamamos de su operadora. Hemos recibido una solicitud de cambio de SIM a su nombre y debemos cancelarla."),
        dict(say="Para cancelarla, confírmeme su PIN y el código que le va a llegar ahora por SMS.", opts=[
            ("Darle el PIN y el código", False, "Error: acabas de ayudarle a hacer el cambio de SIM. Es lo que SIRENA hace."),
            ("Colgar y llamar al número oficial de mi operadora", True, "Correcto: verificas por el canal oficial y además pones un PIN a tu línea."),
            ("Decirle que me llame mañana", False, "No des pie a más llamadas: cuelga y verifica tú.")])],
        "Quien te llama y te pide el PIN o un código no es tu operadora. Verifica llamando tú.")),
    120: ("call", _c("sirena2", "SIRENA · «Director»", "número desconocido", [
        dict(say="Soy yo, el director. Necesito una transferencia urgente a un proveedor nuevo. Es confidencial, no lo hables con nadie."),
        dict(say="La voz se oye rara por el mal móvil. Hazlo ahora o perdemos el contrato.", opts=[
            ("Hacer la transferencia", False, "Error: urgencia + secreto + voz distinta = fraude por voz sintética."),
            ("Devolver la llamada al número registrado del director", True, "Correcto: callback al número que tú tienes, y doble aprobación."),
            ("Pedir una palabra de verificación acordada", True, "Muy bien: una palabra acordada de antemano desmonta la voz clonada.")])],
        "El fraude por voz usa urgencia y secreto. El protocolo es devolver la llamada y exigir doble aprobación.")),
    121: ("sms", _s("sirena3", "BANCO-DEMO", "Detectamos movimientos de una cuenta mula asociada a su nombre. Para evitar una investigación, entre a http://banco-demo-legal.example/aclarar", [
        ("Entrar al enlace para aclararlo", False, "Error: usan el miedo a la «investigación» para robarte datos."),
        ("No abrir nada y llamar al banco con el número de la tarjeta", True, "Correcto: nunca aclares nada desde un enlace de un SMS."),
        ("Reenviarlo a un amigo para que lo revise", False, "No reenvíes el enlace: bórralo y repórtalo.")],
        "El miedo a una investigación es una palanca clásica del smishing.")),
    122: ("call", _c("sirena4", "SIRENA", "número oculto", [
        dict(say="Veo que estás cerrando mis casos. Mala idea. Si no me das tu código de verificación, bloquearé tus cuentas."),
        dict(say="Solo dime los seis dígitos que acaban de llegarte y todo queda en paz.", opts=[
            ("Dárselos para evitar problemas", False, "Error: ceder a una amenaza te hace más vulnerable."),
            ("Colgar, guardar el número y reportarlo", True, "Correcto: no negocias, guardas la evidencia y reportas."),
            ("Contestar con otra amenaza", False, "No entres en su juego ni ataques de vuelta: preserva la evidencia.")])],
        "Ante amenazas: no cedes, no respondes con otra amenaza y conservas la evidencia.")),
    127: ("sms", _s("clon1", "BANCO-DEMO", "Autorizamos un cargo de 1.00 en su tarjeta. ¿Lo reconoce? Responda SI o NO. Si no, pulse http://banco-demo-aclaraciones.example", [
        ("Pulsar el enlace", False, "Error: el cargo de 1.00 es una prueba de tarjeta; el enlace roba tus datos."),
        ("Bloquear la tarjeta desde la app oficial y llamar al banco", True, "Correcto: usas el canal oficial."),
        ("Responder SI para quitarme el aviso", False, "No respondas: confirmas que tu número está activo.")],
        "Un cargo de 1.00 puede ser una prueba de tarjeta (card testing). Actúa por el canal oficial.")),
    128: ("sms", _s("clon2", "OFERTAS-YA", "Reloj de lujo por solo 49. Quedan 2 unidades. Solo transferencia o tarjetas regalo: http://ofertas-relampago-demo.example", [
        ("Comprarlo, es una ganga", False, "Error: precio imposible + pago irreversible = tienda fantasma."),
        ("Ignorarlo y verificar el dominio antes de pagar nada", True, "Correcto: dominio nuevo, sin contacto y pago irreversible son señales claras."),
        ("Pagar solo con tarjeta regalo para no arriesgar", False, "Justo las tarjetas regalo son irreversibles: no es seguro.")],
        "Una tienda que solo acepta pagos irreversibles es una tienda fantasma.")),
    129: ("call", _c("clon3", "Paquetería · Aduana", "+00 555 0177", [
        dict(say="Su pedido está retenido en aduana. Para liberarlo confirme el número de su tarjeta y el código de seguridad."),
        dict(say="Si no lo confirma ahora, el paquete se devolverá y se cobrará una multa.", opts=[
            ("Darle los datos de la tarjeta", False, "Error: acabas de entregar tu tarjeta a un estafador."),
            ("Colgar y consultar el envío en la web oficial", True, "Correcto: consultas el estado en el sitio oficial."),
            ("Darle solo el número, sin el código", False, "Con el número ya pueden hacer pruebas de tarjeta: no des ningún dato.")])],
        "Nadie legítimo te pide los datos de tu tarjeta por teléfono para «liberar» un paquete.")),
    130: ("sms", _s("clon4", "CLONADOR", "Me cerraste el circuito. Si quieres que pare, paga 500 en tarjetas regalo. Ya sé quién eres.", [
        ("Pagar para que pare", False, "Error: la extorsión no para al pagar; vuelve más fuerte."),
        ("No responder, guardar la captura y denunciar", True, "Correcto: conservas la evidencia y lo entregas a la autoridad."),
        ("Responderle con otra amenaza", False, "No respondas ni ataques de vuelta: eso te debilita legalmente.")],
        "Ante una extorsión: no pagar, no responder, guardar la evidencia y denunciar.")),
}
for _id, (_k, _d) in ADV_EVENTS.items():
    if _k == "sms": SMS.append(_d); SMS_BY_ID[_d["id"]] = _d
    else: CALLS.append(_d); CALL_BY_ID[_d["id"]] = _d
SCAM_CALLS[:] = [c["id"] for c in CALLS if c["kind"] == "scam" and not c["id"].startswith(("sirena", "clon"))]
SCAM_SMS[:] = [s["id"] for s in SMS if s["kind"] == "scam" and not s["id"].startswith(("sirena", "clon"))]
