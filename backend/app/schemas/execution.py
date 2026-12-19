from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class RunExecutionRequest(BaseModel):
    workflow_id: str
    input_payload: Dict[str, Any] = Field(default_factory=dict)
    trigger_source: str = Field(default="manual", max_length=64)


class ExecutionStepResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    node_key: str
    node_type: str
    node_label: str
    step_order: int
    status: str
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration_ms: Optional[float] = None


class ExecutionLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    node_key: Optional[str] = None
    level: str
    message: str
    metadata_json: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ExecutionSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    workflow_id: str
    workflow_name_snapshot: str
    trigger_source: str
    status: str
    error_message: Optional[str] = None
    retry_of_execution_id: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration_ms: Optional[float] = None
    created_at: datetime


class ExecutionDetailResponse(ExecutionSummaryResponse):
    input_payload: Dict[str, Any] = Field(default_factory=dict)
    output_payload: Optional[Dict[str, Any]] = None
    steps: List[ExecutionStepResponse] = Field(default_factory=list)
    logs: List[ExecutionLogResponse] = Field(default_factory=list)


class DemoSupportWebhookRequest(BaseModel):
    customer_email: str = Field(..., min_length=3, max_length=255)
    subject: str = Field(..., min_length=2, max_length=255)
    message: str = Field(..., min_length=5, max_length=4000)
    channel: str = Field(default="web_portal", max_length=64)
