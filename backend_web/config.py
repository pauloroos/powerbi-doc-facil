"""
Configuração do backend web (variáveis de ambiente).
"""
import os
from pathlib import Path

# Auth
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24h

# DB (SQLite para desenvolvimento; PostgreSQL em produção)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")

# Storage (arquivos .docx e metadados)
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Stripe
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")
STRIPE_PRICE_ID_MONTHLY = os.getenv("STRIPE_PRICE_ID_MONTHLY", "")

# CORS
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
