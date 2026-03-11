"""
CRUD de organizações e projetos (requer auth).
"""
import os
import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import User, Organization, OrganizationMember, Project, Document, DocumentVersion
from ..schemas import OrganizationCreate, OrganizationResponse, ProjectCreate, ProjectResponse, DocumentResponse, DocumentVersionResponse
from ..auth import get_current_user
from ..config import UPLOAD_DIR
from ..audit import log_action
from pydantic import BaseModel

router = APIRouter(prefix="/organizations", tags=["organizations"])


def _member_or_404(db: Session, org_id: str, user_id: str) -> OrganizationMember:
    m = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org_id,
        OrganizationMember.user_id == user_id,
    ).first()
    if not m:
        raise HTTPException(status_code=404, detail="Organização não encontrada")
    return m


# --- Organizations ---
@router.get("", response_model=List[OrganizationResponse])
def list_organizations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    members = db.query(OrganizationMember).filter(OrganizationMember.user_id == user.id).all()
    org_ids = [m.organization_id for m in members]
    orgs = db.query(Organization).filter(Organization.id.in_(org_ids)).all()
    return orgs


@router.post("", response_model=OrganizationResponse)
def create_organization(
    body: OrganizationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if db.query(Organization).filter(Organization.slug == body.slug).first():
        raise HTTPException(status_code=400, detail="Slug já em uso")
    org = Organization(name=body.name, slug=body.slug)
    db.add(org)
    db.commit()
    db.refresh(org)
    member = OrganizationMember(organization_id=org.id, user_id=user.id, role="admin")
    db.add(member)
    db.commit()
    return org


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(
    org_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organização não encontrada")
    return org


# --- Projects ---
@router.get("/{org_id}/projects", response_model=List[ProjectResponse])
def list_projects(
    org_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    projects = db.query(Project).filter(Project.organization_id == org_id).all()
    return projects


@router.post("/{org_id}/projects", response_model=ProjectResponse)
def create_project(
    org_id: str,
    body: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    if db.query(Project).filter(Project.organization_id == org_id, Project.slug == body.slug).first():
        raise HTTPException(status_code=400, detail="Slug do projeto já existe nesta organização")
    project = Project(organization_id=org_id, name=body.name, slug=body.slug)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


# --- Documents ---
class DocumentCreate(BaseModel):
    name: str


@router.post("/{org_id}/projects/{project_id}/documents", response_model=DocumentResponse)
def create_document(
    org_id: str,
    project_id: str,
    body: DocumentCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    doc = Document(project_id=project_id, name=body.name)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    log_action(user_id=user.id, organization_id=org_id, action="document.created", resource_type="document", resource_id=doc.id)
    return doc


@router.get("/{org_id}/projects/{project_id}/documents", response_model=List[DocumentResponse])
def list_documents(
    org_id: str,
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    docs = db.query(Document).filter(Document.project_id == project_id).all()
    return docs


@router.get("/{org_id}/projects/{project_id}/documents/{doc_id}/versions", response_model=List[DocumentVersionResponse])
def list_versions(
    org_id: str,
    project_id: str,
    doc_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.project_id == project_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    versions = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc_id).all()
    return versions


@router.post("/{org_id}/projects/{project_id}/documents/{doc_id}/versions/upload")
def upload_version(
    org_id: str,
    project_id: str,
    doc_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.project_id == project_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    last = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc_id).order_by(DocumentVersion.version_number.desc()).first()
    version_number = (last.version_number + 1) if last else 1
    safe_name = file.filename or "document.docx"
    if not safe_name.lower().endswith(".docx"):
        safe_name = safe_name + ".docx" if not safe_name.endswith(".") else "document.docx"
    rel_path = os.path.join(org_id, project_id, doc_id, f"v{version_number}_{safe_name}")
    full_path = UPLOAD_DIR / rel_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    with open(full_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    version = DocumentVersion(
        document_id=doc_id,
        version_number=version_number,
        author_id=user.id,
        file_path=rel_path,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    log_action(user_id=user.id, organization_id=org_id, action="document_version.uploaded", resource_type="document_version", resource_id=version.id)
    return {"id": version.id, "version_number": version_number, "file_path": rel_path}
