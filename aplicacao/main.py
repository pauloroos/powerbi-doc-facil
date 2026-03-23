"""
Power BI Doc Facil - Entrypoint (API + navegador).
Inicia a API local e abre o frontend no navegador.
Para o app desktop (Electron): .\\run_app.ps1 ou, em aplicacao\\frontend, npm run electron:dev.
"""
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
import os
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.helpers import get_user_data_dir

get_user_data_dir()

PORT = int(os.getenv("PBDOC_API_PORT", "8765"))
URL = f"http://127.0.0.1:{PORT}"


def start_api():
    from api.server import run_server
    run_server(port=PORT)


def main():
    thread = threading.Thread(target=start_api, daemon=True)
    thread.start()
    for _ in range(30):
        try:
            import urllib.request
            urllib.request.urlopen(URL, timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    else:
        print("API não iniciou a tempo.")
        sys.exit(1)

    dist = ROOT / "frontend" / "dist" / "index.html"
    if dist.exists():
        print("Frontend encontrado. Abrindo no navegador:", URL)
    else:
        print("Frontend não buildado. Abrindo apenas a API:", URL)
        print("Para ter a interface: cd aplicacao/frontend && npm install && npm run build")
    webbrowser.open(URL)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
