from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.integrations.service import (
    serialize_integration,
    test_integration_connection,
    upsert_integration,
)
from app.models.entities import Customer, Integration, User
from app.schemas.integration import (
    IntegrationCreateOrUpdateRequest,
    IntegrationResponse,
    IntegrationTestResponse,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/integrations", tags=["Integrations"])


@router.get("", response_model=List[IntegrationResponse])
def list_integrations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(Integration)
        .filter(Integration.owner_id == current_user.id)
        .order_by(Integration.provider.asc(), Integration.name.asc())
        .all()
    )
    return [IntegrationResponse(**serialize_integration(row)) for row in rows]


@router.post("", response_model=IntegrationResponse, status_code=status.HTTP_201_CREATED)
def create_or_update_integration(
    payload: IntegrationCreateOrUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    integration = upsert_integration(
        db=db,
        owner_id=current_user.id,
        provider=payload.provider,
        name=payload.name.strip(),
        description=payload.description.strip(),
        config_public=payload.config_public,
        secrets=payload.secrets,
    )
    record_audit_event(
        db,
        "integration.configure",
        "integration",
        current_user.id,
        integration.id,
        {"provider": integration.provider, "secret_keys": sorted(payload.secrets.keys())},
    )
    return IntegrationResponse(**serialize_integration(integration))


@router.post("/{integration_id}/test", response_model=IntegrationTestResponse)
async def test_integration(
    integration_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    integration = (
        db.query(Integration)
        .filter(Integration.id == integration_id, Integration.owner_id == current_user.id)
        .first()
    )
    if not integration:
        raise NotFoundError("Integration not found.")

    connected, message, mock_mode, details = await test_integration_connection(db, integration)
    return IntegrationTestResponse(
        integration_id=integration.id,
        status=integration.status,
        connected=connected,
        message=message,
        mock_mode=mock_mode,
        checked_at=datetime.now(timezone.utc),
        details=details,
    )


@router.get("/customers/sample")
def list_sample_customers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.query(Customer).filter(Customer.owner_id == current_user.id).all()
    return {
        "customers": [
            {
                "id": c.id,
                "email": c.email,
                "full_name": c.full_name,
                "company": c.company,
                "plan_tier": c.plan_tier,
                "account_status": c.account_status,
                "lifetime_value": c.lifetime_value,
                "open_tickets": c.open_tickets,
            }
            for c in rows
        ]
    }
