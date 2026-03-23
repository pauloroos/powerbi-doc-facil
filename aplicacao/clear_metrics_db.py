"""
Limpa todos os dados do banco de métricas (execuções e datasets) para testar do zero.
Mantém o esquema das tabelas. Execute a partir da pasta aplicacao:

  python clear_metrics_db.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.generation_history import clear_all_runs

if __name__ == "__main__":
    clear_all_runs()
    print("Banco de métricas limpo. Pode testar do zero.")
