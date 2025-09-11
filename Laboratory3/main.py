import os
from pathlib import Path
from flask import Flask, render_template, request
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
from werkzeug.utils import secure_filename

# ----- Config Flask -----
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'  # carpeta para imágenes subidas
Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)

# ----- Carga del modelo -----
# Coloca model.h5 junto a este archivo main.py
MODEL_PATH = Path(__file__).parent / "model.h5"
model = load_model(MODEL_PATH)

# Etiquetas (ajusta si tu mapeo es distinto)
dic = {0: 'Cat', 1: 'Dog'}

# Tamaño de entrada (debe coincidir con el entrenamiento)
IMG_SIZE = (100, 100)

def preprocess(img_path):
    """Carga imagen, redimensiona, escala y deja en shape (1, h, w, 3)."""
    img = image.load_img(img_path, target_size=IMG_SIZE)
    arr = image.img_to_array(img) / 255.0
    arr = np.expand_dims(arr, axis=0)
    return arr

def predict_label(img_path, low=0.15, high=0.85):
    """Devuelve etiqueta 'Cat'/'Dog' si la confianza es alta, o el valor crudo."""
    x = preprocess(img_path)
    pred = model.predict(x)[0][0]  # valor entre 0 y 1 (asumiendo salida sigmoide)
    if pred > high:
        return dic[1]  # Dog
    elif pred < low:
        return dic[0]  # Cat
    else:
        # zona gris: devuelve probabilidad con 3 decimales
        return f"Uncertain ({pred:.3f})"

# ----- Rutas -----
@app.route("/", methods=['GET'])
def main():
    return render_template("index.html")

@app.route("/submit", methods=['POST'])
def get_output():
    if 'my_image' not in request.files:
        return render_template("index.html", prediction="No file part")
    file = request.files['my_image']
    if file.filename == '':
        return render_template("index.html", prediction="No selected file")

    # Guardar la imagen subida
    filename = secure_filename(file.filename)
    save_path = Path(app.config['UPLOAD_FOLDER']) / filename
    file.save(save_path)

    # Predecir
    p = predict_label(str(save_path))

    # Render con resultados
    img_rel_path = f"{app.config['UPLOAD_FOLDER']}/{filename}"
    return render_template("index.html", prediction=p, img_path=img_rel_path)

if __name__ == '__main__':
    # Usa 5001 para evitar conflicto con AirPlay en macOS
    app.run(debug=True, port=5001)
