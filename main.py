"""
PowerBI Doc Builder Pro - Entrypoint.
Inicia a API local e abre a janela PyWebView com o frontend.
"""
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PORT = 8765
URL = f"http://127.0.0.1:{PORT}"


class Api:
    """API exposta ao frontend via PyWebView para ações nativas (ex.: seletor de pasta)."""

    def choose_folder(self):
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askdirectory(title="Selecione a pasta com arquivos .pbix")
        root.destroy()
        return path or ""


def start_api():
    from api.server import run_server
    run_server(port=PORT)


def main():
    # Iniciar API em thread
    thread = threading.Thread(target=start_api, daemon=True)
    thread.start()
    # Aguardar servidor subir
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

    # Verificar se frontend foi buildado
    dist = ROOT / "frontend" / "dist" / "index.html"
    if not dist.exists():
        print("Frontend não encontrado. Execute: cd frontend && npm run build")
        print("Abrindo API no navegador:", URL)
        webbrowser.open(URL)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        return

    try:
        import webview
        api = Api()
        webview.create_window(
            "PowerBI Doc Builder Pro",
            URL,
            width=1200,
            height=800,
            min_size=(800, 600),
            js_api=api,
        )
        webview.start(debug=False)
    except ImportError:
        print("PyWebView não instalado. Abrindo no navegador:", URL)
        webbrowser.open(URL)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
