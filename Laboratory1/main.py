from pathlib import Path
from flask import Flask
from flask_restful import Resource, Api, reqparse, abort
import json

app = Flask("VideoAPI")
api = Api(app)

parser = reqparse.RequestParser(bundle_errors=True)
parser.add_argument('title', required=True, location=['json','form','args'])
parser.add_argument('uploadDate', type=int, required=False, location=['json','form','args'])

'''videos = {
    'video1': {'title': 'Hello World in Python','uploadDate': 20210917},
    'video2': {'title': 'Why Matlab is the best language Ever','uploadDate': 20211117}
}'''

DATA_PATH = Path(__file__).parent / "videos.json"

with open('videos.json','r') as f:
    videos = json.load(f)

def write_changes_to_file():
    # Ordena por uploadDate, tratando None como 0
    ordered = dict(sorted(videos.items(),
                        key=lambda kv: kv[1].get("uploadDate") or 0))
    # Actualiza la referencia global conservando el dict original
    videos.clear()
    videos.update(ordered)
    # Escribe archivo con ruta conocida
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(videos, f, ensure_ascii=False, indent=2)
    app.logger.info(f"videos.json actualizado en {DATA_PATH}")

# Llamada inicial (si quieres un dump al arrancar)
# write_changes_to_file()

class Videos(Resource):
    def get(self):
        return videos, 200

    def post(self):
        args = parser.parse_args()
        next_id = 1 + max([int(k[5:]) for k in videos if k.startswith('video')], default=0)
        vid = f"video{next_id}"
        videos[vid] = {'title': args['title'], 'uploadDate': args.get('uploadDate')}
        write_changes_to_file()
        return {vid: videos[vid]}, 201

class IdVideo(Resource):
    def get(self, video_id):
        if video_id not in videos:
            abort(404, message=f"Video {video_id} not found!")
        return videos[video_id], 200

    def put(self, video_id):
        args = parser.parse_args()
        videos[video_id] = {'title': args['title'], 'uploadDate': args.get('uploadDate')}
        write_changes_to_file()
        return {video_id: videos[video_id]}, 201

    def delete(self, video_id):
        if video_id not in videos:
            abort(404, message=f"Video {video_id} not found!")
        del videos[video_id]
        write_changes_to_file()
        return "", 204

api.add_resource(Videos, "/videos", strict_slashes=False)
api.add_resource(IdVideo, "/video/<string:video_id>", strict_slashes=False)

if __name__ == "__main__":
    # Evita doble ejecución del módulo por el reloader:
    app.run(debug=True, use_reloader=False, host="127.0.0.1", port=5001)
