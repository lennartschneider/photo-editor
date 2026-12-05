"""Öffnet den Photo Editor als eigenes Fenster ohne Adressleiste (App-Modus von Chrome oder Edge).

    pythonw app_window.py <port> <url>            wartet, bis der Server antwortet, und öffnet dann das Fenster
    python  app_window.py <port> <url> --dry-run  zeigt nur, was gestartet würde
    ... --profile=ORDNER                          eigenes Browserprofil (z. B. für Tests)

Verwendet standardmäßig dein normales Browserprofil, damit zuletzt geöffnete Ordner und Berechtigungen erhalten bleiben.
Findet sich weder Chrome noch Edge, öffnet sich die Seite im Standardbrowser.
"""
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser


def browser_candidates():
    env = os.environ
    roots = [env.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData") if env.get(k)]
    for root in roots:
        yield os.path.join(root, "Google", "Chrome", "Application", "chrome.exe")
    for root in roots:
        yield os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe")
    yield "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    yield "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        found = shutil.which(name)
        if found:
            yield found


def find_browser():
    return next((p for p in browser_candidates() if p and os.path.isfile(p)), None)


def wait_for(port, timeout=30.0):
    end = time.time() + timeout
    while time.time() < end:
        try:
            socket.create_connection(("127.0.0.1", port), 0.3).close()
            return True
        except OSError:
            time.sleep(0.1)
    return False


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    port, url = int(args[0]), args[1]
    browser = find_browser()
    profile = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--profile=")), None)
    cmd = [browser, f"--app={url}", "--window-size=1440,900"] if browser else None
    if cmd and profile:
        cmd += [f"--user-data-dir={profile}", "--no-first-run"]
    if "--dry-run" in sys.argv:
        print("Browser:", browser or "(keiner gefunden – Standardbrowser)")
        print("Befehl: ", " ".join(f'"{c}"' if " " in c else c for c in cmd) if cmd else f"webbrowser.open({url})")
        return 0
    wait_for(port)
    if not cmd:
        webbrowser.open(url)
        return 0
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(cmd, creationflags=flags, close_fds=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
