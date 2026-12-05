"""Lokaler Server des Photo Editors.

Liefert die App aus und liest/schreibt die zentrale Bibliothek (photo-editor-library.json) in diesem Ordner.
Nur von diesem Rechner erreichbar (127.0.0.1).

    python server.py                      # normaler Start (Port 8765)
    python server.py --port 8767 --data X # Testlauf mit eigenem Datenordner
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
LIB_NAME = "photo-editor-library.json"
CONFIG_NAME = "photo-editor-config.json"   # merkt sich einen abweichenden Speicherort
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/design-system.css": ("design-system.css", "text/css; charset=utf-8"),
    "/design-system.js": ("design-system.js", "text/javascript; charset=utf-8"),
    "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json; charset=utf-8"),
    "/sw.js": ("sw.js", "text/javascript; charset=utf-8"),
    "/icon-192.png": ("icon-192.png", "image/png"),
    "/icon-512.png": ("icon-512.png", "image/png"),
    "/icon-maskable-512.png": ("icon-maskable-512.png", "image/png"),
}
MAX_BODY = 200 * 1024 * 1024
BACKUP_EVERY = 10 * 60   # höchstens alle 10 Minuten ein neuer Sicherungsstand
BACKUP_KEEP = 10

lock = threading.Lock()
config_dir = APP_DIR      # Standard-Speicherort; hier liegt auch die Konfiguration
data_dir = APP_DIR        # aktueller Speicherort der Bibliothek
expect_file = False       # am gewählten Ort muss die Datei vorhanden sein (Laufwerk/Cloud weg?)
port = 8765
last_backup = 0.0


def read_library():
    """Gibt (Revision, Rohbytes) zurück. Revision "0" = noch keine Datei."""
    if not data_dir.is_dir():
        raise OSError(f"Speicherort nicht erreichbar: {data_dir}")
    try:
        raw = (data_dir / LIB_NAME).read_bytes()
    except FileNotFoundError:
        if expect_file:   # niemals still mit einer leeren Bibliothek weitermachen
            raise OSError(f"Die Einstellungsdatei fehlt am Speicherort {data_dir}")
        return "0", None
    return hashlib.sha1(raw).hexdigest(), raw


def backup_current():
    """Sichert den bisherigen Stand, bevor er überschrieben wird."""
    global last_backup
    src = data_dir / LIB_NAME
    if not src.exists() or time.time() - last_backup < BACKUP_EVERY:
        return
    folder = data_dir / "backups"
    folder.mkdir(exist_ok=True)
    shutil.copy2(src, folder / time.strftime("library-%Y%m%d-%H%M%S.json"))
    last_backup = time.time()
    for old in sorted(folder.glob("library-*.json"))[:-BACKUP_KEEP]:
        old.unlink()


def write_atomic(path, raw):
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    for attempt in range(10):   # Virenscanner / Cloud-Sync halten die Datei manchmal kurz fest
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.2)


def load_config():
    global data_dir, expect_file
    data_dir, expect_file = config_dir, False
    try:
        cfg = json.loads((config_dir / CONFIG_NAME).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return
    if cfg.get("dir"):
        data_dir, expect_file = Path(cfg["dir"]), bool(cfg.get("expectFile"))


def save_config():
    path = config_dir / CONFIG_NAME
    if data_dir == config_dir:
        path.unlink(missing_ok=True)
    else:
        write_atomic(path, json.dumps({"dir": str(data_dir), "expectFile": expect_file}, ensure_ascii=False).encode("utf-8"))


def location_info():
    return {"dir": str(data_dir), "file": str(data_dir / LIB_NAME), "exists": (data_dir / LIB_NAME).is_file(),
            "available": data_dir.is_dir(), "defaultDir": str(config_dir), "isDefault": data_dir == config_dir}


def change_location(new_dir, use_existing):
    """Verlegt die Bibliothek. Gibt (HTTP-Status, Antwort) zurück. Überschreibt nie eine vorhandene Datei."""
    global data_dir, expect_file, last_backup
    new = Path(str(new_dir).strip().strip('"')).expanduser()
    if not new.is_absolute() or not new.is_dir():
        return 400, {"error": "Diesen Ordner gibt es nicht. Bitte einen vorhandenen Ordner mit vollständigem Pfad angeben."}
    new = new.resolve()
    if new == data_dir:
        return 200, location_info()
    current, target = data_dir / LIB_NAME, new / LIB_NAME
    if target.exists():
        if not use_existing:
            return 409, {"exists": True, "file": str(target)}
        found = json.loads(target.read_text(encoding="utf-8"))
        if found.get("v") != 2 or not isinstance(found.get("photos"), dict):
            return 400, {"error": "Die Datei im Zielordner ist keine Bibliothek des Photo Editors."}
    elif current.exists():
        raw = current.read_bytes()
        write_atomic(target, raw)
        if target.read_bytes() != raw:
            raise OSError("Die Kopie am neuen Ort ist unvollständig")
    old_dir = data_dir
    data_dir, expect_file = new, target.exists()
    save_config()
    last_backup = 0.0
    if current.exists():   # alten Stand aufheben statt löschen, damit es nur noch eine aktive Datei gibt
        folder = old_dir / "backups"
        folder.mkdir(exist_ok=True)
        os.replace(current, folder / time.strftime("umgezogen-%Y%m%d-%H%M%S.json"))
    return 200, location_info()


def choose_folder(start):
    """Windows-/Mac-Ordnerdialog in einem eigenen Prozess (Tk verträgt keine Server-Threads)."""
    code = ("import sys,tkinter as tk\nfrom tkinter import filedialog\n"
            "r=tk.Tk();r.withdraw();r.attributes('-topmost',True)\n"
            "p=filedialog.askdirectory(initialdir=sys.argv[1],title='Speicherort für die Einstellungen',mustexist=True)\n"
            "sys.stdout.write(p)")
    res = subprocess.run([sys.executable, "-c", code, start], capture_output=True, timeout=600,
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if res.returncode:
        raise OSError("Der Ordnerdialog konnte nicht geöffnet werden. Bitte den Pfad eintippen.")
    picked = res.stdout.decode("utf-8").strip()
    return str(Path(picked)) if picked else None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, body, ctype="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def local_request(self):
        # Fremde Webseiten (auch per DNS-Trick) dürfen die Bibliothek weder lesen noch ändern
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin.split("//")[-1] in hosts)

    def api_allowed(self):
        # Eigener Header: erzwingt bei fremden Seiten eine Vorabfrage, die dieser Server nicht beantwortet
        return self.local_request() and self.headers.get("X-PhotoEditor") == "1"

    def library_payload(self):
        rev, raw = read_library()
        data = None if raw is None else json.loads(raw.decode("utf-8"))
        return {"rev": rev, "data": data}

    def do_GET(self):
        path = self.path.split("?")[0]
        if not self.local_request():
            return self.send(403, {"error": "forbidden"})
        if path == "/api/library":
            if not self.api_allowed():
                return self.send(403, {"error": "forbidden"})
            try:
                with lock:
                    return self.send(200, self.library_payload())
            except (OSError, ValueError) as err:
                # Beschädigte Datei niemals stillschweigend durch eine leere ersetzen
                return self.send(500, {"error": f"{LIB_NAME} ist nicht lesbar: {err}"})
        if path == "/api/location":
            if not self.api_allowed():
                return self.send(403, {"error": "forbidden"})
            return self.send(200, location_info())
        if path in STATIC:
            name, ctype = STATIC[path]
            try:
                return self.send(200, (APP_DIR / name).read_bytes(), ctype)
            except FileNotFoundError:
                pass
        self.send(404, {"error": "not found"})

    def read_json_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= MAX_BODY:
            raise ValueError("ungültige Länge")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_PUT(self):
        if self.path != "/api/library" or not self.api_allowed():
            return self.send(403, {"error": "forbidden"})
        try:
            body = self.read_json_body()
            data = body["data"]
            if data.get("v") != 2 or not isinstance(data.get("photos"), dict):
                raise ValueError("unbekanntes Format")
            with lock:
                rev, _ = read_library()
                if body.get("rev") != rev:   # ein anderer Tab hat inzwischen gespeichert
                    return self.send(409, self.library_payload())
                raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                backup_current()
                write_atomic(data_dir / LIB_NAME, raw)
                global expect_file
                if data_dir != config_dir and not expect_file:
                    expect_file = True
                    save_config()
                return self.send(200, {"rev": hashlib.sha1(raw).hexdigest()})
        except (OSError, ValueError, KeyError, AttributeError) as err:
            self.send(500, {"error": str(err)})

    def do_POST(self):
        if not self.api_allowed():
            return self.send(403, {"error": "forbidden"})
        if self.path.startswith("/api/location"):
            return self.post_location()
        self.post_archive()

    def post_location(self):
        try:
            if self.path == "/api/location/choose":
                start = str(data_dir if data_dir.is_dir() else config_dir)
                return self.send(200, {"dir": choose_folder(start)})
            if self.path == "/api/location/reveal":
                if sys.platform == "win32":
                    os.startfile(data_dir)
                else:
                    subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(data_dir)])
                return self.send(200, {"ok": True})
            if self.path == "/api/location":
                body = self.read_json_body()
                with lock:
                    return self.send(*change_location(body["dir"], bool(body.get("useExisting"))))
            self.send(404, {"error": "not found"})
        except (OSError, ValueError, KeyError, AttributeError, subprocess.SubprocessError) as err:
            self.send(500, {"error": str(err)})

    def post_archive(self):
        """Hebt eine Kopie alter Einstellungsdateien auf, bevor die App sie im Fotoordner löscht."""
        if self.path != "/api/archive":
            return self.send(403, {"error": "forbidden"})
        try:
            body = self.read_json_body()
            content = body["content"].encode("utf-8")
            safe = re.sub(r"[^\w.\- ]+", "_", body["name"])[-120:]
            folder = data_dir / "backups" / "migrated"
            folder.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha1(content).hexdigest()[:8]
            target = folder / f"{time.strftime('%Y%m%d-%H%M%S')}-{digest}-{safe}"
            write_atomic(target, content)
            if target.read_bytes() != content:
                raise OSError("Sicherungskopie unvollständig")
            self.send(200, {"ok": True})
        except (OSError, ValueError, KeyError, AttributeError) as err:
            self.send(500, {"error": str(err)})


class Server(ThreadingHTTPServer):
    allow_reuse_address = False   # unter Windows könnten sonst zwei Server denselben Port belegen
    daemon_threads = True


def main():
    global config_dir, port
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--data", type=Path, default=APP_DIR)
    args = ap.parse_args()
    port, config_dir = args.port, args.data.resolve()
    config_dir.mkdir(parents=True, exist_ok=True)
    load_config()
    try:
        server = Server(("127.0.0.1", port), Handler)
    except OSError:
        print(f"Port {port} ist schon belegt. Läuft der Photo Editor bereits in einem anderen Fenster?")
        sys.exit(1)
    print(f"Photo Editor läuft: http://localhost:{port}/index.html")
    print(f"Einstellungen: {data_dir / LIB_NAME}")
    print("Dieses Fenster offen lassen, solange du arbeitest.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
