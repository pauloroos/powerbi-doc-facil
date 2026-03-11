"""
Fluxos de aprovação e solicitações de aprovação.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from ..database import get_db
from ..models import User, OrganizationMember, Project, ApprovalFlow, ApprovalRequest, DocumentVersion
from ..auth import get_current_user
from ..audit import log_action

router = APIRouter(prefix="/organizations", tags=["approvals"])


def _member_or_404(db: Session, org_id: str, user_id: str) -> OrganizationMember:
    m = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org_id,
        OrganizationMember.user_id == user_id,
    ).first()
    if not m:
        raise HTTPException(status_code=404, detail="Organização não encontrada")
    return m


class ApprovalFlowCreate(BaseModel):
    name: str
    steps: List[str]  # user ids ou roles


@router.get("/{org_id}/projects/{project_id}/approval-flows")
def list_approval_flows(
    org_id: str,
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    flows = db.query(ApprovalFlow).filter(ApprovalFlow.project_id == project_id).all()
    return [{"id": f.id, "name": f.name} for f in flows]


@router.post("/{org_id}/projects/{project_id}/approval-flows")
def create_approval_flow(
    org_id: str,
    project_id: str,
    body: ApprovalFlowCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    import json
    f = ApprovalFlow(project_id=project_id, name=body.name, steps=json.dumps(body.steps))
    db.add(f)
    db.commit()
    db.refresh(f)
    log_action(user_id=user.id, organization_id=org_id, action="approval_flow.created", resource_type="approval_flow", resource_id=f.id)
    return {"id": f.id, "name": f.name}


@router.get("/{org_id}/approval-requests", summary="Dashboard de aprovações")
def list_approval_requests(
    org_id: str,
    status_filter: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _member_or_404(db, org_id, user.id)
    projects = db.query(Project).filter(Project.organization_id == org_id).all()
    project_ids = [p.id for p in projects]
    flows = db.query(ApprovalFlow).filter(ApprovalFlow.project_id.in_(project_ids)).all()
    flow_ids = [f.id for f in flows]
    q = db.query(ApprovalRequest).filter(ApprovalRequest.flow_id.in_(flow_ids))
    if status_filter:
        q = q.filter(ApprovalRequest.status == status_filter)
    requests = q.all()
    return [{"id": r.id, "document_version_id": r.document_version_id, "status": r.status} for r in requests]
