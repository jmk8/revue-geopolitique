"""Serveur local de la revue + lanceur.

Lancement (raccourci bureau) : pythonw server.py
  - si le serveur tourne déjà : déclenche un rafraîchissement et ouvre Firefox ;
  - sinon : démarre le serveur, lance la récupération des flux, ouvre Firefox.
Le serveur s'arrête seul après IDLE_HOURS sans aucune requête (page fermée).
"""
import json
import logging
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import fetch

HOST, PORT = "127.0.0.1", 8765
URL = f"http://{HOST}:{PORT}/"
IDLE_HOURS = 2
ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css"), "/world.json": ("world.json", "application/json")}

(ROOT / "logs").mkdir(exist_ok=True)
logging.basicConfig(filename=ROOT / "logs" / "revue.log", level=logging.INFO, encoding="utf-8",
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("revue")


class State:
    lock = threading.Lock()
    running = False
    message = ""
    error = None
    last_activity = time.time()


def refresh_async():
    with State.lock:
        if State.running:
            return False
        State.running, State.error, State.message = True, None, "Démarrage…"

    def run():
        try:
            fetch.build(progress=lambda m: setattr(State, "message", m))
        except Exception as exc:
            log.exception("Échec du rafraîchissement")
            State.error = str(exc)
        finally:
            State.running, State.message = False, ""

    threading.Thread(target=run, daemon=True).start()
    return True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        log.debug(fmt, *args)

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        State.last_activity = time.time()
        if not self._host_ok():
            return self._send(403, {"error": "forbidden"})
        path = self.path.split("?", 1)[0]
        if path in STATIC:
            name, ctype = STATIC[path]
            return self._send(200, (WEB / name).read_bytes(), ctype)
        if path == "/api/news":
            if fetch.NEWS_FILE.exists():
                return self._send(200, fetch.NEWS_FILE.read_bytes())
            return self._send(200, {"generated": None, "items": [], "errors": []})
        if path == "/api/status":
            return self._send(200, {"running": State.running, "message": State.message, "error": State.error})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        State.last_activity = time.time()
        if not self._host_ok():
            return self._send(403, {"error": "forbidden"})
        if self.path == "/api/refresh":
            started = refresh_async()
            return self._send(202, {"started": started})
        self._send(404, {"error": "not found"})


class ExclusiveServer(ThreadingHTTPServer):
    """Sous Windows, SO_REUSEADDR laisserait un 2e processus prendre le même port :
    on exige l'exclusivité pour que la détection « déjà lancé » fonctionne."""
    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def open_firefox(url=URL):
    candidates = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Mozilla Firefox" / "firefox.exe",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Mozilla Firefox" / "firefox.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Mozilla Firefox" / "firefox.exe",
    ]
    for exe in candidates:
        if exe.is_file():
            subprocess.Popen([str(exe), url])
            return
    webbrowser.open(url)


def idle_watchdog(server):
    while True:
        time.sleep(60)
        if not State.running and time.time() - State.last_activity > IDLE_HOURS * 3600:
            log.info("Inactif depuis %dh : arrêt du serveur", IDLE_HOURS)
            server.shutdown()
            return


def main():
    try:
        server = ExclusiveServer((HOST, PORT), Handler)
    except OSError:
        # Déjà lancé : on demande un rafraîchissement et on ouvre la page.
        try:
            urllib.request.urlopen(urllib.request.Request(URL + "api/refresh", data=b"", method="POST"), timeout=5)
        except Exception as exc:
            log.warning("Port %d occupé mais serveur injoignable : %s", PORT, exc)
        open_firefox()
        return
    log.info("Serveur démarré sur %s", URL)
    refresh_async()
    threading.Thread(target=idle_watchdog, args=(server,), daemon=True).start()
    threading.Timer(0.3, open_firefox).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
