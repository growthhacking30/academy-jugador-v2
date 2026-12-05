# GrowthHacking 3.0 Academy — paquete de jugador

> ⚠️ **Software propietario — esto NO es de código abierto.** Aunque el
> repositorio sea visible, el uso, copia, redistribución o modificación sin
> permiso escrito del titular está prohibido. Ver [`LICENSE`](LICENSE) /
> [`LICENCIA.txt`](LICENCIA.txt) para los términos completos.

Este repositorio contiene **solo lo necesario para jugar**: el juego completo
(niveles, historia, laboratorio), sin el servidor del árbitro, sin el bot de
administración y sin las herramientas internas del organizador.

**Acceso privado:** si estás leyendo esto, El Padrino te invitó como
colaborador de solo lectura. No compartas este repositorio ni tu acceso —
pídele a quien quieras invitar que escriba al
bot de Telegram [@ElPadrinoGrowth_bot](https://t.me/ElPadrinoGrowth_bot).

## Instalar y jugar

### Termux (Android)
```bash
pkg update && pkg install git python termux-api ffmpeg mpv -y
git clone https://github.com/growthhacking30/academy-jugador-v2
cd academy-jugador-v2
pip install -r requirements.txt   # opcional: voz/IA real, si pones tus propias claves
python hackacademy.py
```

### Linux / Parrot OS
```bash
git clone https://github.com/growthhacking30/academy-jugador-v2
cd academy-jugador-v2
pip3 install -r requirements.txt   # opcional
python3 hackacademy.py
```

Todo lo demás (claves de ElevenLabs/Groq, multijugador con un árbitro,
vincular tu Telegram) es opcional — el juego funciona completo sin nada de
eso. Ver `API.md` para configurar lo opcional, y `LEEME_CARPETAS.txt` para
cómo se organizan los archivos una vez que juegas.

## Qué NO está aquí (a propósito)

El servidor del árbitro, el bot del Padrino y las herramientas de generación
de flags/voces/empaquetado son del organizador — no hacen falta para jugar y
no se reparten. Si tienes dudas de algún nivel, pregúntale al Padrino por
Telegram.
