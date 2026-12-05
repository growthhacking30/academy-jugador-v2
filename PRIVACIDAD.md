# Privacidad y telemetría · GROWTHHACKING 3.0 ACADEMY

**No hay telemetría.** El juego no envía analíticas, métricas de uso, errores, ni ningún dato tuyo a mí, a Anthropic ni a nadie. No hay un
servidor "de la Academy" que reciba información. Esto es verificable leyendo el código: busca `urllib`, `requests` o `socket` en los `.py`
y verás que las ÚNICAS conexiones de red posibles son estas cinco, todas opcionales y solo cuando TÚ las activas:

| Servicio | Cuándo se usa | A dónde se conecta |
|---|---|---|
| **ElevenLabs** | solo si pones tu clave y activas voz IA | `api.elevenlabs.io` |
| **Groq** | solo si pones tu clave y entras al laboratorio de IA o llamas al Padrino | `api.groq.com` |
| **OpenRouter** | solo si Groq falla o no tiene clave, y TÚ pusiste la clave de OpenRouter | `openrouter.ai` |
| **Telegram** (bot del Padrino) | solo si ejecutas `padrino_bot.py` con un token | `api.telegram.org` |
| **Tu árbitro** (Tailscale) | solo si conectas a un host al iniciar o desde la pantalla de Tailscale | el host que TÚ escribas |

Si nunca configuras ninguna clave ni te conectas a un árbitro, el juego **no hace ninguna petición de red** (salvo que abras el mapa/perfil en
`http://127.0.0.1:...`, que es un servidor local en tu propio dispositivo, no sale a Internet).

**Qué se guarda y dónde (solo en tu dispositivo):**
- `claves/` — tus API keys, con permisos 600 (solo tu usuario puede leerlas). Nunca se transmiten a otro lado que no sea el servicio
  correspondiente (p. ej. tu clave de Groq solo se envía a `api.groq.com`).
- `usuarios/` — tus partidas guardadas (progreso, puntaje). Quedan en tu dispositivo o en tu propio árbitro si juegas en equipo.
- `registros/` — un log de errores local, para que tú (o yo, si me lo compartes) pueda depurar fallos. No se envía a ningún lado solo.
- `datos/arbitro_data.json` y `datos/flags.json` — solo existen si TÚ corres `arbitro_server.py`; viven en tu propio servidor.

**Cifrado:**
- Las claves se guardan con permisos de archivo restringidos (600), no cifradas en disco (Python puro no trae un gestor de secretos del
  sistema operativo sin dependencias extra). Si quieres cifrado en reposo, guárdalas en un volumen cifrado de tu sistema (LUKS, VeraCrypt,
  el cifrado de almacenamiento de Android).
- La comunicación con ElevenLabs/Groq/OpenRouter/Telegram va siempre por HTTPS (TLS), igual que con cualquier app seria.
- Los paquetes de distribución (ver `COMPARTIR.md`) se entregan como un **zip cifrado con contraseña (AES-256)** y, dentro, el código en
  bytecode (no como texto fuente). Esto protege el contenido en tránsito y en reposo mientras lo compartes; no es una protección absoluta
  contra alguien que invierta mucho esfuerzo en desempacarlo (ningún software que corre en el dispositivo del usuario puede serlo al 100%).
