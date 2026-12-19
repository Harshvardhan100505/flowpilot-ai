from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.security import mask_sensitive_data
from app.models.entities import AuditLog


def record_audit_event(
    db: Session,
    action: str,
    resource_type: str,
    user_id: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    event = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=mask_sensitive_data(details or {}),
    )
    db.add(event)
    db.commit()
