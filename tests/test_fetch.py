"""Tests de fetch.http_get sur un petit serveur local (aucun accès à Internet)."""
import gzip
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import fetch

BODY = b"<?xml version='1.0'?><rss>" + b"x" * 5000 + b"</rss>"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body = gzip.compress(BODY) if self.path != "/plain" else BODY
        self.send_response(200)
        if self.path == "/gzip":
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class HttpGet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_texte_brut(self):
        self.assertEqual(fetch.http_get(self.base + "/plain"), BODY)

    def test_gzip_annonce(self):
        self.assertEqual(fetch.http_get(self.base + "/gzip"), BODY)

    def test_gzip_non_annonce(self):
        # cas des flux de l'ONU : contenu gzip sans en-tête Content-Encoding
        self.assertEqual(fetch.http_get(self.base + "/silent"), BODY)

    def test_gzip_tronque(self):
        # lecture limitée (pages d'articles) : on garde le début décompressé, sans erreur
        out = fetch.http_get(self.base + "/gzip", limit=40)
        self.assertTrue(BODY.startswith(out))


if __name__ == "__main__":
    unittest.main()
