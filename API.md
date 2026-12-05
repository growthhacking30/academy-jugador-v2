# Qué APIs puedes registrar, dónde y cómo funcionan

Todas son OPCIONALES. El juego funciona sin ninguna (voz del móvil en vez de ElevenLabs, respuestas locales del Padrino en vez de IA real,
modo offline en vez de multijugador). Pones las claves desde el juego: menú → **Claves** (tecla K).

## 1. ElevenLabs — voz realista y radio
- **Para qué:** las voces de los personajes y del Padrino, y el efecto de radio en el chat de equipo.
- **Dónde:** [elevenlabs.io](https://elevenlabs.io) → crea una cuenta gratuita → `Profile` (o `elevenlabs.io/app/settings/api-keys`) → copia tu API key.
- **Plan gratis:** un cupo de caracteres al mes (varía; revisa tu panel). El juego avisa cuántos te quedan en Claves → estado.
- **Cómo funciona aquí:** `claves/elevenlabs_key.txt` (nunca la escribas en el chat de Claude). Cuando se acaban los créditos o no hay
  clave, el juego usa automáticamente la voz del sistema (`termux-tts-speak` / `espeak`), sin romperse.

## 2. Groq — IA real del Padrino y del laboratorio
- **Para qué:** el laboratorio de IA (módulo 17) y la llamada de consulta al Padrino (respuestas que no se repiten).
- **Dónde:** [console.groq.com/keys](https://console.groq.com/keys) → regístrate gratis → `Create API Key`.
- **Plan gratis:** Groq ofrece modelos gratuitos con límites de uso por minuto/día (consulta su panel; cambia con el tiempo).
- **Cómo funciona aquí:** `claves/groq_key.txt`. Si Groq falla (límite alcanzado, sin red) y tienes OpenRouter configurado, el juego
  reintenta ahí automáticamente.

## 3. OpenRouter — respaldo de IA si Groq falla
- **Para qué:** segunda opción de IA cuando Groq no responde.
- **Dónde:** [openrouter.ai/keys](https://openrouter.ai/keys) → crea cuenta gratis → genera una clave.
- **Plan gratis:** modelos marcados `:free` (p. ej. `openrouter/free`) sin costo, con límites de uso.
- **Cómo funciona aquí:** `claves/openrouter.key`, opción 8 de Claves.

## 4. Telegram — el bot @ElPadrinoGrowth_bot
- **Para qué:** que la gente te escriba al Padrino desde Telegram, fuera del juego.
- **Dónde:** abre Telegram → busca **@BotFather** → `/newbot` (o usa tu bot existente @ElPadrinoGrowth_bot) → te da un **token**. Guárdalo
  tú; si ya lo compartiste en algún chat, revócalo ahí mismo con `/revoke`.
- **Costo:** gratis siempre.
- **Cómo funciona aquí:** `claves/telegram.key` (o la variable de entorno `TELEGRAM_BOT_TOKEN`), opción 9 de Claves. Luego ejecutas
  `python3 padrino_bot.py` en un dispositivo con Internet (puede ser el mismo servidor del árbitro). Limita 8 mensajes por minuto por chat
  y solo responde texto.

## 5. Tailscale — jugar en equipo
- **Para qué:** conectar varios jugadores a tu árbitro (`arbitro_server.py`) sin abrir puertos a Internet.
- **Dónde:** [tailscale.com](https://tailscale.com) → crea cuenta gratis (hasta 100 dispositivos en el plan gratuito) → instala la app en
  cada dispositivo → todos quedan en tu "tailnet" con direcciones `100.x.y.z`.
- **Costo:** gratis para uso personal/pequeños grupos.
- **Cómo funciona aquí:** no se guarda ninguna "clave" de Tailscale en el juego; solo guardamos el host (`100.x.y.z`) al que te conectas,
  en `datos/tailscale.json`, y el juego comprueba si ese puerto responde (● activo / ○ inactivo). Instala y abre la app de Tailscale en tu
  teléfono/PC tú mismo; el juego no la instala por ti.
