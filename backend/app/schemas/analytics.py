from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ExecutionTrendPoint(BaseModel):
    date: str
    succeeded: int
    failed: int
    total: int
    success_rate: float


class IntegrationUsagePoint(BaseModel):
    name: str
    provider: str
    status: str
    usage_count: int


class RecentActivityItem(BaseModel):
    execution_id: str
    workflow_id: str
    workflow_name: str
    status: str
    trigger_source: str
    duration_ms: Optional[float] = None
    created_at: datetime


class DashboardAnalyticsResponse(BaseModel):
    total_workflows: int
    active_workflows: int
    total_executions: int
    successful_executions: int
    failed_executions: int
    running_executions: int
    success_rate_pct: float
    avg_execution_duration_ms: float
    knowledge_documents_count: int
    connected_integrations_count: int
    execution_trend: List[ExecutionTrendPoint]
    top_integrations: List[IntegrationUsagePoint]
    recent_activity: List[RecentActivityItem]
