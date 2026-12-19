from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.entities import User
from app.schemas.analytics import DashboardAnalyticsResponse
from app.services.analytics_service import compute_dashboard_analytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardAnalyticsResponse)
def get_dashboard_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = compute_dashboard_analytics(db, current_user.id)
    return DashboardAnalyticsResponse(**data)
