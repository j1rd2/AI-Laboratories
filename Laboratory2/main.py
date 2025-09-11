from flask import Flask, render_template
from flask_wtf import FlaskForm
from wtforms import FileField, SubmitField
from wtforms.validators import InputRequired
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)

# Seguridad y carpeta de subida
app.config['SECRET_KEY'] = 'supersecretkey'  
app.config['UPLOAD_FOLDER'] = 'static/files'

# Formulario
class UploadFileForm(FlaskForm):
    file = FileField("File", validators=[InputRequired()])
    submit = SubmitField("UploadFile")

# Rutas
@app.route('/', methods=['GET', 'POST'])
@app.route('/home', methods=['GET', 'POST'])
def home():
    form = UploadFileForm()
    if form.validate_on_submit():
        f = form.file.data
        # Asegura ruta absoluta y nombre seguro
        save_path = os.path.join(
            os.path.abspath(os.path.dirname(__file__)),
            app.config['UPLOAD_FOLDER'],
            secure_filename(f.filename)
        )
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        f.save(save_path)
        return "File has been uploaded"
    return render_template('index.html', form=form)

if __name__ == '__main__':
    # Usa 5001 para evitar conflictos en macOS
    app.run(debug=True, port=5001)
