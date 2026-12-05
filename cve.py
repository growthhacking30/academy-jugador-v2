# -*- coding: utf-8 -*-
"""Biblioteca CVE de la Academy: fichas educativas SEGMENTADAS por tema. Cada ficha se desbloquea al resolver el nivel relacionado.
Solo contiene información defensiva y pública (qué es, a qué afecta, cómo se corrige y qué aprender); nada de pasos de explotación.
Casi todas las fichas son CVE reales (consultables en nvd.nist.gov). Cuando una técnica no corresponde a un único CVE concreto
(porque es específica de cada aplicación, como IDOR o un formulario sin token CSRF), la ficha usa su CWE real (cwe.mitre.org):
la categoría oficial de MITRE para ese tipo de debilidad."""

SEGMENTOS = [
    ("acceso", "🔐", "Acceso remoto (SSH)"), ("auth", "🔑", "Autenticación y contraseñas"), ("web", "🌐", "Servidores y aplicaciones web"),
    ("local", "🐧", "Escalada de privilegios local"), ("red", "📡", "Red y protocolos"), ("cadena", "📦", "Cadena de suministro y librerías"),
]

# id, segmento, nombre, cvss(aprox.), afecta, que_es, arreglo, leccion, niveles (basta resolver UNO para desbloquear), mitigacion
FICHAS = [
 dict(id="CVE-2015-5600", seg="acceso", nombre="OpenSSH · keyboard-interactive", cvss="8.5", afecta="OpenSSH hasta 6.9",
      que="Con el modo keyboard-interactive se podía pedir muchos intentos de contraseña en una sola conexión y saltarse el límite MaxAuthTries, facilitando la fuerza bruta.",
      fix="Actualizar OpenSSH; mientras tanto desactivar ChallengeResponseAuthentication (o KbdInteractiveAuthentication).",
      leccion="Un límite de intentos solo sirve si no hay caminos alternativos que lo eludan. Cierra todos los métodos de acceso que no uses.", niveles=[6, 12, 37]),
 dict(id="CVE-2016-10009", seg="acceso", nombre="ssh-agent · ruta de módulos PKCS#11", cvss="7.3", afecta="OpenSSH anterior a 7.4",
      que="ssh-agent podía cargar módulos desde una ruta de búsqueda no confiable. Si reenviabas el agente a un host comprometido, ese host podía intentar ejecutar código en tu equipo.",
      fix="Actualizar a OpenSSH 7.4 o superior y no reenviar el agente (ForwardAgent) a servidores que no controlas.",
      leccion="Reenviar credenciales a un servidor es darle una parte de tu confianza. Aplica mínimo privilegio también a tus claves.", niveles=[6, 37]),
 dict(id="CVE-2021-41773", seg="web", nombre="Apache 2.4.49 · salto de ruta", cvss="7.5", afecta="Apache HTTP Server 2.4.49",
      que="Un fallo de normalización de rutas permitía salir del directorio publicado y leer archivos que no debían servirse.",
      fix="Actualizar a 2.4.51 o superior (la 2.4.50 no lo cerró del todo) y mantener «Require all denied» en los directorios fuera del sitio.",
      leccion="La versión exacta importa: un banner «Apache 2.4.49» le dice a cualquiera qué buscar. Oculta versiones y parchea pronto.", niveles=[6, 10, 71, 176, 193]),
 dict(id="CVE-2023-25690", seg="web", nombre="Apache · división de peticiones (mod_proxy)", cvss="9.8", afecta="Apache HTTP Server 2.4.0 a 2.4.55 (corregido en 2.4.56)",
      que="Con ciertas reglas RewriteRule/ProxyPassMatch, una petición manipulada podía dividirse en dos y colar contenido hacia el servidor interno.",
      fix="Actualizar a 2.4.56 o superior y revisar las reglas de reescritura que reenvían partes de la URL.",
      leccion="En el laboratorio, web01 usa Apache 2.4.58: NO está afectado. Comparar versión contra rango afectado evita falsos positivos en un informe.", niveles=[6, 10, 22]),
 dict(id="CVE-2015-2213", seg="web", nombre="WordPress · inyección SQL", cvss="7.5", afecta="WordPress anterior a 4.2.4",
      que="Una validación insuficiente permitía inyección SQL en el núcleo del gestor de contenidos.",
      fix="Actualizar el núcleo, los temas y los plugins; usar actualizaciones automáticas de seguridad.",
      leccion="Los gestores de contenido son blanco frecuente: inventario de versiones y parches rápidos.", niveles=[32, 48, 174, 191]),
 dict(id="CVE-2015-3438", seg="web", nombre="WordPress · XSS en comentarios", cvss="4.3", afecta="WordPress anterior a 4.1.2",
      que="Un comentario especialmente construido podía ejecutar script en el navegador de quien lo viera (XSS almacenado).",
      fix="Actualizar a 4.1.2 o superior; escapar la salida y aplicar una política CSP.",
      leccion="Todo dato de usuario es no confiable: se escapa al mostrarlo, siempre.", niveles=[32, 175]),
 dict(id="CVE-2021-44228", seg="cadena", nombre="Log4Shell · Apache Log4j", cvss="10.0", afecta="Log4j 2.0-beta9 a 2.14.1",
      que="La librería de registros interpretaba ciertas cadenas dentro de los mensajes y podía acabar cargando código remoto. Estaba en miles de aplicaciones como dependencia oculta.",
      fix="Actualizar Log4j (2.17.1 o superior en la rama 2.x) y mantener un inventario de dependencias (SBOM).",
      leccion="No sabes qué librerías llevas dentro hasta que las listas. Un SBOM convierte días de pánico en una búsqueda.", niveles=[34, 86]),
 dict(id="CVE-2024-3094", seg="cadena", nombre="xz/liblzma · puerta trasera", cvss="10.0", afecta="xz 5.6.0 y 5.6.1",
      que="Código malicioso insertado en las versiones publicadas de xz alteraba el comportamiento de SSH en algunos sistemas. Se descubrió antes de llegar a las distribuciones estables.",
      fix="Volver a una versión anterior limpia / actualizar según el aviso de tu distribución.",
      leccion="La confianza en quien mantiene un proyecto también es superficie de ataque. Verifica firmas y vigila cambios raros.", niveles=[86, 8]),
 dict(id="CVE-2014-0160", seg="red", nombre="Heartbleed · OpenSSL", cvss="7.5", afecta="OpenSSL 1.0.1 a 1.0.1f",
      que="Un error en la extensión «heartbeat» de TLS dejaba leer trozos de memoria del servidor, que podían contener claves o contraseñas.",
      fix="Actualizar OpenSSL, regenerar certificados y claves, y cambiar contraseñas.",
      leccion="Un parche no basta si la clave ya pudo filtrarse: hay que rotar secretos.", niveles=[30]),
 dict(id="CVE-2017-0144", seg="red", nombre="EternalBlue · SMBv1", cvss="8.1", afecta="Windows con SMBv1 sin el boletín MS17-010",
      que="Un fallo en SMBv1 permitía ejecución remota y propagación automática (usado por el ransomware WannaCry).",
      fix="Instalar MS17-010, desactivar SMBv1 y no exponer el puerto 445 a Internet.",
      leccion="Un servicio heredado olvidado es el camino de menor resistencia: apágalo si no lo usas.", niveles=[5, 15, 36]),
 dict(id="CVE-2021-4034", seg="local", nombre="PwnKit · pkexec", cvss="7.8", afecta="polkit (pkexec) en la mayoría de distribuciones Linux antes del parche de 2022",
      que="Un error en pkexec permitía a un usuario local sin privilegios obtener root.",
      fix="Actualizar polkit; como medida temporal, quitar el bit SUID a pkexec.",
      leccion="Los binarios SUID son privilegios concentrados: inventaríalos y reduce los que sobren.", niveles=[24, 38]),
 dict(id="CVE-2021-3156", seg="local", nombre="Baron Samedit · sudo", cvss="7.8", afecta="sudo 1.8.2 a 1.8.31p2 y 1.9.0 a 1.9.5p1",
      que="Un desbordamiento de memoria en sudo permitía a un usuario local obtener root sin conocer la contraseña.",
      fix="Actualizar sudo a 1.9.5p2 o superior.",
      leccion="Hasta la herramienta de seguridad puede fallar: parchea también lo que te protege.", niveles=[38, 24]),
 dict(id="CVE-2022-0847", seg="local", nombre="Dirty Pipe · núcleo de Linux", cvss="7.8", afecta="Núcleo Linux 5.8 y posteriores hasta los parches de 2022",
      que="Un fallo en el manejo de tuberías permitía sobrescribir archivos de solo lectura y escalar privilegios.",
      fix="Actualizar el núcleo a una versión corregida y reiniciar.",
      leccion="Actualizar el núcleo exige reinicio: planifica ventanas de mantenimiento.", niveles=[24, 41]),
 dict(id="CWE-250", seg="local", nombre="GTFOBins · privilegios de sudo innecesarios", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier sistema con una regla sudo NOPASSWD sobre un binario que GTFOBins (gtfobins.github.io) cataloga como «de escape»",
      que="No es un fallo de software: es una mala configuración. Si sudo permite ejecutar sin contraseña un binario que puede invocar una shell (vim, less, find, etc.), cualquiera con esa regla se convierte en root.",
      fix="Auditar `sudo -l` con regularidad, aplicar mínimo privilegio (NOPASSWD solo donde de verdad hace falta) y revisar el catálogo GTFOBins contra tus reglas de sudoers.",
      leccion="La causa no está en el binario, está en la regla: un `vim`/`less` perfectamente parcheado sigue siendo una puerta abierta si sudo lo permite sin contraseña.", niveles=[162, 179]),
 dict(id="CVE-2021-21972", seg="web", nombre="VMware vCenter · SSRF a ejecución remota", cvss="9.8", afecta="VMware vCenter Server 6.5, 6.7 y 7.0 (plugin vRealize Operations)",
      que="Un endpoint sin autenticar aceptaba una petición que el propio servidor reenviaba (SSRF) y permitía subir y ejecutar un archivo, llegando a ejecución remota de código.",
      fix="Aplicar el parche oficial de VMware y, mientras tanto, bloquear el acceso al plugin desde redes no confiables.",
      leccion="El SSRF rara vez se queda en «leer metadatos»: aquí escaló hasta control total del servidor. Nunca lo trates como un hallazgo menor.", niveles=[180]),
 dict(id="CVE-2015-9235", seg="web", nombre="JWT · bypass con algoritmo «none» (jsonwebtoken)", cvss="7.5", afecta="jsonwebtoken (Node.js) anterior a 4.2.2 y otras bibliotecas JWT de la misma época",
      que="La biblioteca no restringía qué algoritmos aceptaba al verificar un token. Un atacante podía reescribir el token con «alg: none» y el servidor lo aceptaba sin comprobar ninguna firma.",
      fix="Actualizar la biblioteca y, al verificar, indicar explícitamente qué algoritmo(s) se aceptan (nunca «none»).",
      leccion="Un token es tan seguro como la verificación que lo revisa: si el verificador confía en lo que el propio token dice sobre sí mismo, no hay firma que valga.", niveles=[181]),
 dict(id="CVE-2017-5638", seg="web", nombre="Apache Struts2 · inyección OGNL (el fallo detrás de Equifax)", cvss="10.0", afecta="Apache Struts2 2.3.5 a 2.3.31 y 2.5 a 2.5.10",
      que="La cabecera Content-Type se evaluaba como una expresión del lenguaje OGNL sin sanearla, permitiendo ejecutar código arbitrario en el servidor.",
      fix="Actualizar Struts2 a una versión corregida; en general, nunca evaluar como código una entrada que viene del usuario.",
      leccion="Equifax tardó meses en parchear este CVE tras su publicación, y la filtración de 147 millones de personas ocurrió en ese margen. Parchear rápido no es opcional.", niveles=[182]),
 dict(id="CVE-2014-6271", seg="web", nombre="Shellshock · Bash", cvss="9.8", afecta="GNU Bash hasta la versión 4.3 (y parches posteriores que cerraron variantes)",
      que="Bash ejecutaba por error el código que viniera después de la definición de una función exportada como variable de entorno. Cualquier CGI o servicio que pasara datos del usuario a Bash quedaba expuesto.",
      fix="Actualizar Bash a una versión parchada y evitar pasar entrada de usuario directo a un intérprete de shell.",
      leccion="Mismo patrón que la inyección de comandos moderna: nunca mezclar datos del usuario con algo que un intérprete vaya a ejecutar.", niveles=[183]),
 dict(id="CVE-2017-9805", seg="web", nombre="Apache Struts2 · deserialización insegura (plugin REST)", cvss="8.1", afecta="Apache Struts2 2.1.2 a 2.3.33 y 2.5 a 2.5.12",
      que="El plugin REST deserializaba XML de la petición con XStream sin restricciones, permitiendo construir un objeto que ejecutara código al reconstruirse.",
      fix="Actualizar Struts2 a una versión corregida y, si usas XStream, restringir qué clases puede deserializar.",
      leccion="Mismo patrón, dos años después: Struts2 volvió a tropezar con la misma piedra (confiar en datos serializados del cliente).", niveles=[184]),
 dict(id="CWE-611", seg="web", nombre="XXE · entidades externas en XML", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier parser XML que no deshabilite las entidades externas (DTD) antes de procesar XML de un cliente",
      que="Si el parser resuelve una entidad SYSTEM dentro del XML, puede acabar leyendo archivos locales o haciendo peticiones de red en nombre del servidor.",
      fix="Deshabilitar entidades externas y DTD en el parser XML (por defecto en muchas bibliotecas modernas, pero no en todas las versiones heredadas).",
      leccion="Un formato de datos «inofensivo» como XML puede ejecutar efectos secundarios si el parser confía demasiado en él.", niveles=[185]),
 dict(id="CWE-352", seg="web", nombre="CSRF · petición falsificada entre sitios", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier formulario o endpoint que cambie estado usando solo la cookie de sesión como prueba de identidad",
      que="Una página ajena hace que el navegador de la víctima envíe una petición al sitio real, usando su sesión activa, sin que la víctima lo note ni lo autorice.",
      fix="Token anti-CSRF por formulario/sesión y cookie de sesión con SameSite=Strict o Lax.",
      leccion="La cookie prueba que el navegador tiene sesión, no que el usuario quiso hacer esa petición en concreto.", niveles=[186]),
 dict(id="CWE-943", seg="web", nombre="NoSQL Injection · operadores en vez de valores", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Consultas a bases NoSQL (MongoDB y similares) construidas directo con el JSON/objeto que envía el cliente",
      que="Si el campo esperado (p. ej. una contraseña) llega como un objeto con un operador ($ne, $gt...) en vez de un valor, la base de datos lo interpreta como operador, no como dato.",
      fix="Tipar y validar la entrada (rechazar objetos donde se espera un string) y usar los operadores de consulta del driver, nunca JSON crudo del cliente.",
      leccion="La inyección no depende de SQL: cualquier lenguaje de consulta que mezcle código y datos del cliente es vulnerable a su manera.", niveles=[187]),
 dict(id="CWE-601", seg="web", nombre="Open Redirect · redirección no validada", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier endpoint que redirija a una URL tomada de un parámetro sin validarla contra una lista blanca",
      que="El enlace visible empieza en el dominio real y de confianza, pero termina llevando a cualquier sitio externo que el atacante elija: ideal para phishing.",
      fix="Lista blanca de destinos permitidos, o aceptar solo rutas relativas propias; nunca una URL externa arbitraria.",
      leccion="La confianza en un enlace viene del dominio que ves primero. Un atacante que controla el resto de la URL explota justo eso.", niveles=[188]),
 dict(id="CWE-639", seg="web", nombre="IDOR · referencia directa insegura a objetos", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier API o endpoint que use un identificador (p. ej. un ID de pedido) sin comprobar que pertenece a quien hace la petición",
      que="El servidor devuelve el recurso que le pidas por ID, sin verificar que seas su dueño: cambiar el número en la URL expone datos ajenos.",
      fix="Comprobar siempre, en el servidor, que el recurso solicitado pertenece al usuario autenticado (control de acceso por objeto, no solo por endpoint).",
      leccion="Autenticar quién eres no es lo mismo que autorizar qué puedes ver. Son dos comprobaciones distintas y ambas son obligatorias.", niveles=[177]),
 dict(id="CVE-2019-0193", seg="web", nombre="Apache Solr · RCE vía configuración controlada por el cliente (DataImportHandler)", cvss="9.8", afecta="Apache Solr anterior a las versiones parchadas de 2019 con DataImportHandler activo",
      que="El parámetro dataConfig podía apuntar a una configuración controlada por el atacante, incluyendo un script que Solr ejecutaba al procesarla.",
      fix="Actualizar Solr, deshabilitar DataImportHandler si no se usa y nunca aceptar configuración ejecutable desde una petición externa.",
      leccion="Mismo fallo de fondo que una subida de archivos sin validar: el servidor terminó ejecutando algo que vino del cliente, solo que aquí llegó como «configuración» en vez de «archivo».", niveles=[178]),
 dict(id="CWE-307", seg="auth", nombre="Fuerza bruta sin límite de intentos", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier servicio de login (SSH, formularios web, APIs) sin límite de intentos ni bloqueo temporal",
      que="Sin un límite, un atacante puede probar miles o millones de contraseñas contra una cuenta hasta acertar (lo que herramientas como Hydra automatizan).",
      fix="Límite de intentos con bloqueo temporal (fail2ban), contraseñas fuertes y, sobre todo, MFA.",
      leccion="Un límite de intentos es la defensa más barata contra el ataque más mecánico que existe. No tenerlo es casi una invitación.", niveles=[189]),
 dict(id="CWE-916", seg="auth", nombre="Hashes de contraseña sin coste computacional (crackeo con diccionario)", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier sistema que guarde contraseñas con un hash rápido y sin sal (MD5, SHA-1 a secas)",
      que="Un hash rápido permite probar diccionarios enteros en segundos (John the Ripper, hashcat). Sin sal, además, el mismo hash en dos cuentas distintas revela la misma contraseña.",
      fix="Usar un algoritmo lento y con sal diseñado para contraseñas: bcrypt, scrypt o argon2.",
      leccion="No todos los hashes sirven para lo mismo: SHA-256 es rápido y bueno para integridad, pero precisamente por rápido es malo para contraseñas.", niveles=[190]),
 dict(id="CWE-538", seg="web", nombre="Archivos sensibles expuestos en el servidor web (backups olvidados)", cvss="N/A (CWE, no una CVE con puntaje propio)",
      afecta="Cualquier webroot donde queden respaldos, archivos .git, .env o similares accesibles por HTTP",
      que="Un archivo de respaldo (backup.zip) u otro archivo de despliegue olvidado dentro del webroot puede exponer código fuente, credenciales o datos completos, y nada impide descargarlo.",
      fix="Nunca dejar respaldos ni archivos de despliegue dentro del webroot; automatizar su limpieza como parte del propio despliegue.",
      leccion="Herramientas como Nikto y Gobuster existen precisamente porque este error es más común de lo que parece.", niveles=[192]),
]

def _done(scores): return {int(k) for k in scores}

def estado(scores):
    """Devuelve (fichas, desbloqueadas) según los niveles resueltos."""
    d = _done(scores); un = [f for f in FICHAS if any(n in d for n in f["niveles"])]
    return FICHAS, un

def desbloqueada(f, scores): return any(n in _done(scores) for n in f["niveles"])

def nuevas_tras(scores_antes, scores_despues):
    a, b = _done(scores_antes), _done(scores_despues)
    return [f for f in FICHAS if any(n in b for n in f["niveles"]) and not any(n in a for n in f["niveles"])]

def resumen_publico():
    """Texto para el bot de Telegram: solo la lista de temas (no revela fichas, que se ganan jugando)."""
    return "📚 Biblioteca CVE de la Academy\n" + "\n".join(f"{ic} {n}: {sum(1 for f in FICHAS if f['seg'] == k)} fichas" for k, ic, n in SEGMENTOS) + \
           "\n\nLas fichas se desbloquean en el juego al resolver los niveles relacionados."
