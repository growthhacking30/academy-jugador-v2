#!/usr/bin/env bash
# GROWTHHACKING 3.0 ACADEMY · instalador automático
# Funciona en Termux (Android) y en Linux/Parrot OS. Crea un entorno virtual, instala requirements.txt
# y deja todo listo para jugar. No descarga nada de más ni envía datos a ningún lado (ver PRIVACIDAD.md).
set -e
cd "$(dirname "$0")"

echo "── GROWTHHACKING 3.0 ACADEMY · instalador ──"

if command -v termux-info >/dev/null 2>&1 || [ -d "/data/data/com.termux" ]; then
  ENTORNO="termux"; echo "Entorno detectado: Termux (Android)"
else
  ENTORNO="linux"; echo "Entorno detectado: Linux"
fi

# Instala paquetes del sistema con el gestor que haya (apt/dnf/pacman/zypper), con sudo si no somos root.
_instalar_paquetes() {
  local pkgs="$*" SUDO=""
  if [ "$(id -u)" != "0" ]; then
    if command -v sudo >/dev/null 2>&1; then SUDO="sudo"; else echo "  (necesitas permisos de administrador; instala a mano: $pkgs)"; return 1; fi
  fi
  if command -v apt-get >/dev/null 2>&1; then $SUDO apt-get update -y >/dev/null 2>&1 || true; $SUDO apt-get install -y $pkgs >/dev/null 2>&1 && return 0
  elif command -v dnf >/dev/null 2>&1; then $SUDO dnf install -y $pkgs >/dev/null 2>&1 && return 0
  elif command -v pacman >/dev/null 2>&1; then $SUDO pacman -Sy --noconfirm $pkgs >/dev/null 2>&1 && return 0
  elif command -v zypper >/dev/null 2>&1; then $SUDO zypper install -y $pkgs >/dev/null 2>&1 && return 0
  fi
  echo "  No se pudo instalar automáticamente ($pkgs); instálalo a mano."; return 1
}

PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "✗ No se encontró Python 3.10+."
  if [ "$ENTORNO" = "termux" ]; then echo "  Instálalo con: pkg install python"
  else echo "  Instálalo con tu gestor de paquetes (apt install python3 python3-venv python3-pip)"; fi
  exit 1
fi
echo "Python: $($PY --version)"

if [ "$ENTORNO" = "termux" ]; then
  command -v termux-vibrate >/dev/null 2>&1 || { echo "→ Instalando termux-api, ffmpeg y mpv…"; pkg update -y >/dev/null 2>&1 || true; pkg install -y termux-api ffmpeg mpv >/dev/null 2>&1 || echo "  (opcional: instálalos a mano si falla: pkg install termux-api ffmpeg mpv)"; }
  echo "  Recuerda abrir también la app «Termux:API» (misma fuente que Termux) y darle permisos: sin ella termux-api no funciona aunque esté instalado."
else
  if ! command -v mpv >/dev/null 2>&1 && ! command -v ffplay >/dev/null 2>&1 && ! command -v play >/dev/null 2>&1 && ! command -v paplay >/dev/null 2>&1 && ! command -v aplay >/dev/null 2>&1; then
    echo "→ No se encontró reproductor de audio; instalando mpv…"
    _instalar_paquetes mpv || true
  fi
  if ! command -v espeak-ng >/dev/null 2>&1 && ! command -v espeak >/dev/null 2>&1 && ! command -v festival >/dev/null 2>&1; then
    echo "→ No se encontró motor de voz sintética de respaldo (para llamadas sin caché de ElevenLabs); instalando espeak-ng…"
    _instalar_paquetes espeak-ng || true
  fi
fi

_instalar_piper() {
  # Voz neuronal (Piper): mucho más fluida que espeak/festival. Es opcional: si algo falla (sin internet,
  # sin pip, modelo no descargable), el juego sigue con la cadena de respaldo de siempre, en silencio.
  local pip_bin="$1" dir="audio/voces/tts" modelo="es_MX-ald-medium" base="https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/ald/medium"
  command -v piper >/dev/null 2>&1 || { echo "→ Instalando Piper (voz neuronal, opcional)…"; $pip_bin install -q piper-tts 2>/dev/null || $pip_bin install -q piper-tts --break-system-packages 2>/dev/null || true; }
  if command -v piper >/dev/null 2>&1 && [ ! -f "$dir/$modelo.onnx" ]; then
    echo "→ Descargando modelo de voz en español para Piper (una vez, ~60 MB)…"
    mkdir -p "$dir"
    if command -v curl >/dev/null 2>&1 && curl -fsSL -o "$dir/$modelo.onnx" "$base/$modelo.onnx" 2>/dev/null && curl -fsSL -o "$dir/$modelo.onnx.json" "$base/$modelo.onnx.json" 2>/dev/null; then
      echo "  ✓ Modelo de voz instalado: las llamadas sonarán con Piper."
    else
      rm -f "$dir/$modelo.onnx" "$dir/$modelo.onnx.json"
      echo "  No se pudo descargar el modelo (sin internet a huggingface.co, o bloqueado); se sigue usando espeak-ng/espeak/festival mientras tanto."
    fi
  fi
}

# ── entorno virtual (venv) ──
if [ ! -d "venv" ]; then
  echo "→ Creando entorno virtual (venv)…"
  "$PY" -m venv venv 2>/dev/null || { echo "  venv no disponible; se instalará en el sistema."; ENTORNO_VENV=0; }
fi
if [ -f "venv/bin/activate" ]; then
  . venv/bin/activate; PIP="venv/bin/pip"; RUN="venv/bin/python3"
else
  PIP="$PY -m pip"; RUN="$PY"
fi

echo "→ Instalando dependencias de requirements.txt…"
$PIP install --upgrade pip -q 2>/dev/null || true
if ! $PIP install -r requirements.txt -q 2>/tmp/pip_err.log; then
  echo "  Reintentando con --break-system-packages (entornos con Python «externally managed»)…"
  $PIP install -r requirements.txt -q --break-system-packages 2>>/tmp/pip_err.log || echo "  (algunas dependencias opcionales no se instalaron; el juego funciona igual, ver /tmp/pip_err.log)"
fi

if [ "$ENTORNO" = "linux" ]; then _instalar_piper "$PIP"; fi

mkdir -p claves usuarios registros datos
chmod +x jugar.sh 2>/dev/null || true
echo ""
echo "✓ Instalación lista."
echo "  Para jugar:    ./jugar.sh"
echo "  (activa el entorno virtual solo — no hace falta que lo actives tú a mano cada vez)"
echo "  Lee API.md para saber qué claves son opcionales y de dónde sacarlas."
echo "  Lee PRIVACIDAD.md: todo corre en tu dispositivo, sin telemetría."
