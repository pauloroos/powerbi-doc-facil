"""
Power BI Doc Facil - Apenas API.
Inicia somente o servidor FastAPI na porta definida em PBDOC_API_PORT
(ou 8765 por padrao), sem janela desktop.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import os
os.chdir(ROOT)

from core.helpers import get_user_data_dir

get_user_data_dir()

from api.server import run_server

if __name__ == "__main__":
    run_server()
