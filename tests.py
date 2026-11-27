"""Tests HTTP reels : lancer avec python -m unittest -v tests"""
import json
import os
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent


def call(base, method, path, payload=None, token=None):
    headers = {}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["X-Admin-Key"] = token
    req = Request(base + path, data=data, method=method, headers=headers)
    try:
        result = urlopen(req, timeout=4)
    except HTTPError as exc:
        result = exc
    with result:
        raw = result.read()
        return result.status, (json.loads(raw) if raw else None), dict(result.headers)


class RestContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cls.base = f"http://127.0.0.1:{port}"
        cls.proc = subprocess.Popen([sys.executable, str(ROOT / "server.py")], cwd=ROOT,
                                    env={**os.environ, "PORT": str(port), "ADMIN_TOKEN": "demo-local"},
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            try:
                if call(cls.base, "GET", "/health")[0] == 200:
                    return
            except (URLError, ConnectionError):
                time.sleep(0.1)
        raise RuntimeError("Le serveur ne demarre pas")

    @classmethod
    def tearDownClass(cls):
        # Sur Windows, TerminateProcess ne declenche pas finally dans le serveur.
        # On arrete donc les enfants connus via HTTP avant de fermer le serveur.
        try:
            status, data, _ = call(cls.base, "GET", "/api/workers")
            if status == 200:
                for item in data.get("items", []):
                    call(cls.base, "DELETE", "/api/workers/" + item["id"], token="demo-local")
        except (URLError, ConnectionError, OSError):
            pass
        cls.proc.terminate()
        try:
            cls.proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            cls.proc.kill()
            cls.proc.wait(timeout=4)

    def test_01_health(self):
        status, body, _ = call(self.base, "GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_02_system(self):
        status, data, _ = call(self.base, "GET", "/api/system")
        self.assertEqual(status, 200)
        self.assertIsInstance(data["logicalCpuCount"], int)
        status, disk, _ = call(self.base, "GET", "/api/system/disk")
        self.assertEqual(status, 200)
        self.assertGreater(disk["totalBytes"], 0)

    def test_03_unauthorized_and_invalid(self):
        self.assertEqual(call(self.base, "POST", "/api/workers", {"name": "demo"})[0], 401)
        self.assertEqual(call(self.base, "POST", "/api/workers", {"name": ".."}, "demo-local")[0], 400)
        self.assertEqual(call(self.base, "GET", "/api/workers/inconnu")[0], 404)

    def test_04_bad_request_handling(self):
        req = Request(self.base + "/api/workers", data=b"not-json", method="POST",
                      headers={"Content-Type": "application/json", "X-Admin-Key": "demo-local"})
        with self.assertRaises(HTTPError) as exc:
            urlopen(req, timeout=4)
        self.assertEqual(exc.exception.code, 400)
        req = Request(self.base + "/api/workers", data=b"plain", method="POST",
                      headers={"Content-Type": "text/plain"})
        with self.assertRaises(HTTPError) as exc:
            urlopen(req, timeout=4)
        self.assertEqual(exc.exception.code, 415)
        req = Request(self.base + "/api/workers", data=b" " * 4097, method="POST",
                      headers={"Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as exc:
            urlopen(req, timeout=4)
        self.assertEqual(exc.exception.code, 413)

    def test_05_lifecycle_and_limit(self):
        ids = []
        try:
            for k in range(2):
                status, data, headers = call(self.base, "POST", "/api/workers", {"name": f"demo-{k}"}, "demo-local")
                self.assertEqual(status, 201)
                self.assertEqual(data["status"], "running")
                self.assertEqual(headers["Location"], f"/api/workers/{data['id']}")
                ids.append(data["id"])
            self.assertEqual(call(self.base, "POST", "/api/workers", {"name": "troisieme"}, "demo-local")[0], 409)
            self.assertEqual(call(self.base, "GET", f"/api/workers/{ids[0]}")[0], 200)
            self.assertEqual(call(self.base, "DELETE", f"/api/workers/{ids[0]}", token="demo-local")[0], 204)
            self.assertEqual(call(self.base, "GET", f"/api/workers/{ids[0]}")[0], 404)
            ids.pop(0)
        finally:
            for identifier in ids:
                call(self.base, "DELETE", f"/api/workers/{identifier}", token="demo-local")


if __name__ == "__main__":
    unittest.main()
