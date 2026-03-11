"""
Portal de conhecimento: visualização somente leitura com escopo por projeto.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import User, Organization, Project, Document, DocumentVersion

router = APIRouter(prefix="/portal", tags=["portal"])


# Portal usa um token de acesso de somente leitura (futuro: PortalAccess); por ora usa mesmo auth e filtra por projeto
def _get_portal_user(db: Session, token: str = None):
    """Em produção: validar token de portal e retornar user com scope (project_ids)."""
    return None, []


@router.get("/{org_slug}/docs", summary="Listar documentos visíveis no portal")
def portal_list_docs(
    org_slug: str,
    project_slug: str = None,
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.slug == org_slug).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organização não encontrada")
    q = db.query(Project).filter(Project.organization_id == org.id)
    if project_slug:
        q = q.filter(Project.slug == project_slug)
    projects = q.all()
    out = []
    for proj in projects:
        docs = db.query(Document).filter(Document.project_id == proj.id).all()
        for doc in docs:
            vers = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version_number.desc()).first()
            out.append({
                "project": proj.name,
                "document": doc.name,
                "latest_version": vers.version_number if vers else 0,
            })
    return out
