"""
Auditoria: registrar ações críticas em audit_logs.
"""
from typing import Optional, Any
from .database import SessionLocal
from .models import AuditLog


def log_action(
    user_id: Optional[str] = None,
    organization_id: Optional[str] = None,
    action: str = "",
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[Any] = None,
):
    import json
    db = SessionLocal()
    try:
        entry = AuditLog(
            user_id=user_id,
            organization_id=organization_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=json.dumps(details) if details is not None else None,
        )
        db.add(entry)
        db.commit()
    finally:
        db.close()
