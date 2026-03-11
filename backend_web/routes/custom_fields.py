"""
Campos customizáveis: definições por projeto/org e valores por versão.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from ..database import get_db
from ..models import User, OrganizationMember, Project, CustomFieldDefinition, CustomFieldValue, DocumentVersion
from ..auth import get_current_user

router = APIRouter(prefix="/organizations", tags=["custom_fields"])


def _member_or_404(db: Session, org_id: str, user_id: str) -> OrganizationMember:
    m = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org_id,
        OrganizationMember.user_id == user_id,
    ).first()
    if not m:
        raise HTTPException(status_code=404, detail="Organização não encontrada")
    return m


class CustomFieldDefinitionCreate(BaseModel):
    name: str
    field_type: str  # list_values, text, date, integer, decimal
    options: Optional[List[str]] = None
    multi_value: bool = False
    required: bool = False


@router.get("/{org_id}/projects/{project_id}/custom-fields")
def list_custom_fields(
    org_id: str,
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    fields = db.query(CustomFieldDefinition).filter(
        CustomFieldDefinition.organization_id == org_id,
        (CustomFieldDefinition.project_id == project_id) | (CustomFieldDefinition.project_id.is_(None)),
    ).all()
    return [{"id": f.id, "name": f.name, "field_type": f.field_type, "options": f.options, "multi_value": f.multi_value, "required": f.required} for f in fields]


@router.post("/{org_id}/projects/{project_id}/custom-fields")
def create_custom_field(
    org_id: str,
    project_id: str,
    body: CustomFieldDefinitionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    import json
    f = CustomFieldDefinition(
        organization_id=org_id,
        project_id=project_id,
        name=body.name,
        field_type=body.field_type,
        options=json.dumps(body.options) if body.options else None,
        multi_value=body.multi_value,
        required=body.required,
    )
    db.add(f)
    db.commit()
    db.refresh(f)
    return {"id": f.id, "name": f.name}
