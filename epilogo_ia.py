# -*- coding: utf-8 -*-
"""Módulo 28 · Epílogo: IA local y RAG en Termux (herramientas reales: llama.cpp, modelos GGUF, embeddings simples).
Nivel 196, un BONUS que no entra en el camino de ningún personaje ni en ORDER: se desbloquea aparte, solo cuando
el jugador ya completó el curso entero (los tres caminos). El candado vive en hackacademy.py (level_locked)."""
from levels import LEVELS, MODULES, LEVEL_ICON, MODULE_ICON, BADGE_ICON, C, Q, L

MODULES[28] = dict(
    name="IA LOCAL Y RAG EN TERMUX", color=51,
    desc="Instala tu propio modelo de IA sin depender de la nube y arma un RAG con tus propios documentos. "
         "Herramientas reales: llama.cpp, modelos GGUF (TinyLlama, Qwen2.5, Phi-3-mini), embeddings simples para recuperación de texto.")
MODULE_ICON[28] = "🧠"
BADGE_ICON["mod28"] = "🧠"

RAG_DOC = [
    "# Fundamentos de redes neuronales (apuntes para el RAG)",
    "- Una red neuronal es un conjunto de capas de 'neuronas' (nodos) conectadas por pesos numéricos que se ajustan durante el entrenamiento.",
    "- Cada neurona aplica una suma ponderada de sus entradas y una función de activación (ReLU, sigmoide, softmax) para decidir qué tan 'activa' queda.",
    "- El entrenamiento usa descenso de gradiente y retropropagación (backpropagation): compara la salida con la respuesta correcta y ajusta los pesos hacia atrás, capa por capa.",
    "- Un LLM (modelo de lenguaje grande) es una red neuronal tipo Transformer entrenada con enormes cantidades de texto para predecir la siguiente palabra.",
    "- Cuantización (ej. Q4_K_M) reduce la precisión numérica de los pesos para que el modelo quepa y corra en un teléfono, a cambio de algo de calidad.",
    "- RAG (Retrieval-Augmented Generation): antes de responder, el sistema BUSCA los fragmentos más relevantes en tus propios documentos y se los da al modelo como contexto, en vez de confiar solo en lo que 'memorizó' en su entrenamiento.",
]

LEVELS.append(L(
    196, 28, "Epílogo · Tu propio asistente de IA, sin internet",
    ["Terminaste el curso completo. El mundo de la ciberseguridad no se detiene: ahora los analistas también usan IA como copiloto, "
     "pero un profesional no depende siempre de la nube para eso.",
     "Un modelo LOCAL corre dentro de tu propio teléfono: nadie más ve tus preguntas, y funciona sin conexión. llama.cpp es el motor más "
     "usado para esto en Termux porque está escrito en C/C++ puro y compila directo, sin proot ni contenedores.",
     "RAG (Retrieval-Augmented Generation) es la técnica que hace que ese modelo pequeño responda con información concreta: antes de generar "
     "la respuesta, el sistema busca los fragmentos más parecidos a tu pregunta dentro de tus propios documentos y se los entrega como contexto."],
    [
        C("Lee tus apuntes de referencia sobre redes neuronales (serán la base de tu RAG).", "cat",
          [r"cat\s+red_neuronal\.txt"], "cat red_neuronal.txt", RAG_DOC,
          ["cat muestra archivos de texto completos.", "Escribe: cat red_neuronal.txt"]),
        C("Instala las herramientas de compilación que necesita llama.cpp en Termux.", "pkg",
          [r"pkg\s+install\s+git\s+cmake\s+clang\s+-y"], "pkg install git cmake clang -y",
          ["Installing: git cmake clang", "Setting up clang (18.1.8)...", "Setting up cmake (3.30.2)...", "Setting up git (2.46.0)...", "Listo"],
          ["pkg install <paquete1> <paquete2> -y instala varios paquetes de un tirón.", "Escribe: pkg install git cmake clang -y"],
          explain="clang es el compilador de C/C++ de Termux (en vez de gcc); cmake organiza la compilación de un proyecto grande como llama.cpp."),
        C("Clona el repositorio de llama.cpp, el motor que corre modelos GGUF en el teléfono.", "git",
          [r"git\s+clone\s+https://github\.com/ggml-org/llama\.cpp"], "git clone https://github.com/ggml-org/llama.cpp",
          ["Cloning into 'llama.cpp'...", "remote: Enumerating objects: done.", "Receiving objects: 100% (listo)", "Resolving deltas: 100% (listo)"],
          ["Sintaxis: git clone <url>.", "Escribe: git clone https://github.com/ggml-org/llama.cpp"]),
        C("Entra a la carpeta y compila el binario con cmake.", "cmake",
          [r"cd\s+llama\.cpp\s*&&\s*cmake\s+-B\s+build\s*&&\s*cmake\s+--build\s+build\s+--config\s+Release\s+-j4"],
          "cd llama.cpp && cmake -B build && cmake --build build --config Release -j4",
          ["-- Build files have been written to: llama.cpp/build", "[ 10%] Building CXX object ggml/src/...",
           "[ 76%] Building CXX object common/...", "[100%] Built target llama-cli", "(binario listo en build/bin/llama-cli)"],
          ["Primero cmake -B build genera los archivos de compilación, luego cmake --build build los compila.",
           "Escribe: cd llama.cpp && cmake -B build && cmake --build build --config Release -j4"],
          explain="-j4 compila con 4 hilos a la vez; ajusta ese número a los núcleos reales de tu teléfono para que tarde menos."),
        C("Carga un modelo pequeño ya cuantizado (.gguf) y pregúntale algo, dándole como contexto el fragmento relevante de tu documento.",
          "llama-cli", [r"\./build/bin/llama-cli\s+-m\s+\S+\.gguf\s+-p\s+.+"],
          './build/bin/llama-cli -m tinyllama-1.1b-chat.Q4_K_M.gguf -p "Contexto: la retropropagacion ajusta los pesos de atras hacia adelante. Pregunta: que es la retropropagacion? Respuesta:"',
          ["llama_model_loader: loaded meta data with 24 key-value pairs", "llm_load_tensors: offloaded 0/23 layers to GPU",
           "llama_new_context_with_model: n_ctx = 2048",
           "Respuesta: Retropropagación es el proceso que compara la salida de la red con la respuesta correcta y ajusta los pesos de cada "
           "capa, de atrás hacia adelante, para reducir el error.",
           "llama_print_timings: total time = 1842.31 ms"],
          ["-m es el archivo .gguf del modelo, -p es tu pregunta (el prompt) con el contexto ya pegado.",
           'Escribe: ./build/bin/llama-cli -m tinyllama-1.1b-chat.Q4_K_M.gguf -p "tu pregunta con contexto"'],
          explain="Esto YA es un RAG manual: metiste el fragmento relevante de tu documento directo en el prompt (-p), como «Contexto: ...». "
                  "Un script de RAG automatiza buscar ese fragmento por ti en vez de que tú lo copies a mano."),
        Q("¿Qué significa la R de RAG? (una palabra, en español)", [r"recuperaci|busqueda|b.squeda|retrieval"], "recuperación (de información)",
          ["Es lo que el sistema hace ANTES de generar la respuesta.", "recuperación / búsqueda"]),
        Q("¿Por qué un RAG reduce las 'alucinaciones' de un modelo pequeño? (una idea, en español)",
          [r"contexto real|documentos propios|basa.*en|fundament|informacion real|propia informaci"],
          "porque la respuesta se basa en tus propios documentos, no solo en lo que el modelo 'memorizó'",
          ["Piensa en qué le diste como contexto en el paso anterior.",
           "porque responde apoyado en información real que tú le diste, no solo en su memoria de entrenamiento"]),
    ],
    files=["red_neuronal.txt", "notas.txt"], par=220,
    defense="Un modelo local + RAG bien armado es más privado y más preciso que confiar ciegamente en un chatbot en la nube: "
            "sigue siempre validando lo que responde contra fuentes reales, igual que harías con cualquier otra herramienta."))
LEVEL_ICON.update({196: "🧠"})
