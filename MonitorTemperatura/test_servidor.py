import base64
import json
import threading
import unittest
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from monitor import create_interpreter
from servidor import Handler


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.server.interpreter = create_interpreter()
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def post(self, payload, origin=None):
        headers = {"Content-Type": "application/json"}
        if origin:
            headers["Origin"] = origin
        request = Request(
            self.url + "/api/panel",
            data=json.dumps(payload).encode(),
            headers=headers,
        )
        return urlopen(request, timeout=10)

    def test_model_generates_image_for_normal_and_alert(self):
        for temperature, expected in [(24.9, "NORMAL"), (25.3, "ALERTA")]:
            with self.subTest(temperature=temperature):
                with self.post({"zone": "Almacenamiento", "temperature": temperature}) as response:
                    result = json.load(response)
                self.assertEqual(result["model_state"], expected)
                self.assertTrue(0 <= result["score"] <= 1)
                self.assertTrue(base64.b64decode(result["image"]).startswith(b"\x89PNG\r\n\x1a\n"))

    def test_rejects_invalid_readings_and_other_origins(self):
        for payload in [
            {"zone": "Otra", "temperature": 25},
            {"zone": "Recepción", "temperature": "25"},
            {"zone": "Recepción", "temperature": None},
        ]:
            with self.subTest(payload=payload), self.assertRaises(HTTPError) as error:
                self.post(payload)
            self.assertEqual(error.exception.code, 400)
        with self.assertRaises(HTTPError) as error:
            self.post({"zone": "Recepción", "temperature": 25}, "http://example.com")
        self.assertEqual(error.exception.code, 403)

    def test_does_not_serve_project_files(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + "/modelo.tflite", timeout=10)
        self.assertEqual(error.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
