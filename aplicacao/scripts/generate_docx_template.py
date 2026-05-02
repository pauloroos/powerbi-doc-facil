"""
Regenera aplicacao/assets/documentation_template.docx (estilos e margens base).
Execute a partir da pasta aplicacao: py -3.11 scripts/generate_docx_template.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.docx_theme import write_default_template_file  # noqa: E402

if __name__ == "__main__":
    print(write_default_template_file())
