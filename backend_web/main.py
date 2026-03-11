"""
Backend web - API para recursos pagos (organizações, versões, Stripe).
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import CORS_ORIGINS
from .database import engine, Base, get_db
from .routes import auth_routes, organizations, stripe_webhook, custom_fields, approvals, portal

# Criar tabelas
Base.metadata.create_all(bind=engine)

app = FastAPI(title="PowerBI Doc Builder Pro - API Web", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router, prefix="/api")
app.include_router(organizations.router, prefix="/api")
app.include_router(stripe_webhook.router, prefix="/api")
app.include_router(custom_fields.router, prefix="/api")
app.include_router(approvals.router, prefix="/api")
app.include_router(portal.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
