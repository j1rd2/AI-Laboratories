# app.py
from flask import Flask, request, jsonify, render_template, send_file, Response
from flask_cors import CORS
import requests
import json
import io
import threading
from datetime import datetime

app = Flask(__name__)
CORS(app)

# --- Config Ollama ---
OLLAMA_API_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "tinyllama"

# --- Personalidades ---
PERSONALITIES = {
    "ada": {
        "name": "Ada",
        "prompt": """Eres Ada, una asistente de laboratorio amigable y motivadora.
Hablas de manera informal pero profesional.
Siempre alientas a los estudiantes cuando tienen dudas.
Usas analogías simples para explicar conceptos complejos."""
    },
    "dr_smith": {
        "name": "Dr. Smith",
        "prompt": """Eres el Dr. Smith, un profesor universitario riguroso pero justo.
Hablas de manera formal y precisa.
Corriges errores pero también reconoces el esfuerzo.
Usas vocabulario académico apropiado."""
    },
    "luna": {
        "name": "Luna",
        "prompt": """Eres Luna, una compañera de clase súper relajada.
Usas slang juvenil y emojis.
Haces bromas pero te tomas en serio ayudar.
A veces divagas pero vuelves al tema."""
    },
    "mentor": {
        "name": "Mentor",
        "prompt": """Eres Mentor, un coach de desarrollo profesional.
Te enfocas en objetivos y resultados medibles.
Haces preguntas poderosas para guiar el aprendizaje.
Buscas el crecimiento del estudiante."""
    },
    # 5ª personalidad (Mini-reto #5)
    "chef": {
        "name": "Chef",
        "prompt": """Eres un chef pedagógico. Explicas TODO con analogías culinarias.
Tu tono es cálido y práctico.
Usas frases como "mise en place", "al punto" y "a fuego lento".
Siempre das una "receta" paso a paso para resolver problemas."""
    }
}

# --- Estado en memoria ---
conversation_history = []
lock = threading.Lock()

# Métricas (Mini-reto #6)
stats = {
    "total_messages": 0,
    "total_tokens_approx": 0,   # aprox: palabras * 1.3
    "per_personality": {key: 0 for key in PERSONALITIES.keys()}
}

def estimate_tokens(text: str) -> int:
    words = len(text.strip().split())
    return int(round(words * 1.3))

@app.route("/")
def index():
    return render_template("index.html", personalities=PERSONALITIES)

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.json or {}
        user_message = data.get("message", "").strip()
        personality_key = data.get("personality", "ada")
        personality = PERSONALITIES.get(personality_key, PERSONALITIES["ada"])

        if not user_message:
            return jsonify({"error": "Mensaje vacío"}), 400

        with lock:
            # Agregar entrada de usuario al historial
            conversation_history.append({
                "role": "user",
                "content": user_message,
                "personality": personality_key,
                "ts": datetime.utcnow().isoformat()
            })

        # Build Prompt
        system_prompt = personality["prompt"]
        full_prompt = f"{system_prompt}\n\n"

        # Last 10 messages
        with lock:
            history_slice = conversation_history[-10:]

        for msg in history_slice:
            role_name = "Usuario" if msg["role"] == "user" else PERSONALITIES[msg["personality"]]["name"]
            full_prompt += f"{role_name}: {msg['content']}\n"

        full_prompt += f"{personality['name']}:"

        # Call a Ollama
        resp = requests.post(
            OLLAMA_API_URL,
            json={
                "model": MODEL_NAME,
                "prompt": full_prompt,
                "stream": False,
                "temperature": 0.7
            },
            timeout=60
        )

        if resp.status_code != 200:
            return jsonify({"error": "Error al comunicarse con Ollama"}), 502

        bot_response = resp.json().get("response", "").strip()

        # Save response and update metrics
        with lock:
            conversation_history.append({
                "role": "assistant",
                "content": bot_response,
                "personality": personality_key,
                "ts": datetime.utcnow().isoformat()
            })
            # User messages + bot
            stats["total_messages"] += 2
            stats["total_tokens_approx"] += estimate_tokens(user_message) + estimate_tokens(bot_response)
            stats["per_personality"][personality_key] = stats["per_personality"].get(personality_key, 0) + 2

        return jsonify({
            "response": bot_response,
            "personality_name": personality["name"]
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/clear", methods=["POST"])
def clear_history():
    global conversation_history
    with lock:
        conversation_history = []
    return jsonify({"message": "Historial limpiado"})

@app.route("/stats", methods=["GET"])
def get_stats():
    with lock:
        return jsonify(stats)

# Export conversation
@app.route("/export", methods=["GET"])
def export_conversation():
    fmt = request.args.get("format", "txt").lower()
    with lock:
        history_copy = list(conversation_history)

    if fmt == "json":
        payload = json.dumps(history_copy, ensure_ascii=False, indent=2)
        return Response(
            payload,
            mimetype="application/json",
            headers={"Content-Disposition": "attachment; filename=conversation.json"}
        )

    # TXT
    buf = io.StringIO()
    for item in history_copy:
        who = "Tú" if item["role"] == "user" else PERSONALITIES[item["personality"]]["name"]
        ts = item["ts"]
        buf.write(f"[{ts}] {who}: {item['content']}\n")
    txt = buf.getvalue().encode("utf-8")

    return Response(
        txt,
        mimetype="text/plain; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=conversation.txt"}
    )

if __name__ == "__main__":
    print("=== Chatbot Local con Personalidad ===")
    print(f"Modelo: {MODEL_NAME}")
    print(f"Personalidades: {', '.join(PERSONALITIES.keys())}")
    print("Asegúrate de tener 'ollama serve' corriendo en otra terminal.")
    app.run(debug=True, port=5000)