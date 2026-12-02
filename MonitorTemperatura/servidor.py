"""Servidor local del tablero y del panel generado por OpenCV."""

import base64
import json
import math
import traceback
import unicodedata
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import cv2
import numpy as np

from monitor import create_interpreter, draw_panel, predict


ROOT = Path(__file__).parent
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
ZONES = {"Recepción", "Almacenamiento", "Despacho"}


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_bytes(status, "application/json; charset=utf-8", json.dumps(data).encode("utf-8"))

    def valid_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.valid_host():
            self.send_error(403)
            return
        file_info = FILES.get(self.path)
        if file_info is None:
            self.send_error(404)
            return
        name, content_type = file_info
        try:
            content = (ROOT / name).read_bytes()
        except OSError:
            traceback.print_exc()
            self.send_error(500, "No se pudo leer el archivo")
            return
        self.send_bytes(200, content_type, content)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.valid_host() or (origin and origin != f"http://127.0.0.1:{self.server.server_port}"):
            self.send_json(403, {"error": "Origen no permitido."})
            return
        if self.path != "/api/panel":
            self.send_json(404, {"error": "Ruta no encontrada."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Se requiere JSON."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("Tamaño de solicitud inválido.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Se requiere una lectura.")
            zone, temperature = data.get("zone"), data.get("temperature")
            if not isinstance(zone, str) or zone not in ZONES:
                raise ValueError("Zona inválida.")
            if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
                raise ValueError("Temperatura inválida.")
            if not math.isfinite(temperature) or abs(temperature) > np.finfo(np.float32).max / 2:
                raise ValueError("Temperatura fuera del rango del modelo.")
        except (ValueError, OverflowError, UnicodeDecodeError) as error:
            self.send_json(400, {"error": str(error)})
            return
        try:
            score = predict(self.server.interpreter, temperature)
            if not math.isfinite(score):
                raise ValueError("El modelo devolvió un puntaje no finito.")
            panel_zone = unicodedata.normalize("NFKD", zone).encode("ascii", "ignore").decode("ascii")
            panel = draw_panel(panel_zone, temperature, score, show_close_hint=False)
            success, image = cv2.imencode(".png", panel)
            if not success:
                raise RuntimeError("No se pudo generar la imagen.")
            self.send_json(200, {
                "score": score,
                "model_state": "ALERTA" if score >= 0.5 else "NORMAL",
                "image": base64.b64encode(image).decode("ascii"),
            })
        except Exception:
            traceback.print_exc()
            self.send_json(500, {"error": "No se pudo generar el panel. Revisa la terminal del servidor."})


def main():
    interpreter = create_interpreter()
    server = HTTPServer(("127.0.0.1", 8765), Handler)
    server.interpreter = interpreter
    print("Abre http://127.0.0.1:8765/ en el navegador. Pulsa Ctrl+C para terminar.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
