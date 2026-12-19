from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class NodeType(str, Enum):
    TRIGGER = "trigger"
    AI_AGENT = "ai_agent"
    API_REQUEST = "api_request"
    DATABASE_QUERY = "database_query"
    CONDITIONAL_BRANCH = "conditional_branch"
    DATA_TRANSFORMATION = "data_transformation"
    NOTIFICATION = "notification"
    END = "end"


class WorkflowNodeSchema(BaseModel):
    id: str = Field(..., min_length=1, max_length=128, description="Unique node key within workflow")
    type: NodeType
    label: str = Field(..., min_length=1, max_length=255)
    position_x: float = 0.0
    position_y: float = 0.0
    config: Dict[str, Any] = Field(default_factory=dict)
    input_mapping: Dict[str, Any] = Field(default_factory=dict)
    output_mapping: Dict[str, Any] = Field(default_factory=dict)
    status: str = "idle"
    last_error: Optional[str] = None


class WorkflowEdgeSchema(BaseModel):
    id: str = Field(..., min_length=1, max_length=128)
    source: str = Field(..., min_length=1, max_length=128)
    target: str = Field(..., min_length=1, max_length=128)
    source_handle: Optional[str] = None
    target_handle: Optional[str] = None
    condition_label: Optional[str] = None


class WorkflowDefinitionSchema(BaseModel):
    """Strict schema used to validate both user-saved and AI-generated workflows."""
    name: str = Field(..., min_length=2, max_length=255)
    description: str = Field(default="", max_length=2000)
    trigger_type: str = Field(default="manual", max_length=64)
    tags: List[str] = Field(default_factory=list)
    nodes: List[WorkflowNodeSchema] = Field(..., min_length=1)
    edges: List[WorkflowEdgeSchema] = Field(default_factory=list)


class WorkflowCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: str = Field(default="", max_length=2000)
    status: str = Field(default="draft", pattern="^(draft|active|paused|archived)$")
    is_active: bool = True
    trigger_type: str = Field(default="manual", max_length=64)
    tags: List[str] = Field(default_factory=list)
    nodes: List[WorkflowNodeSchema] = Field(default_factory=list)
    edges: List[WorkflowEdgeSchema] = Field(default_factory=list)


class WorkflowUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[str] = Field(default=None, pattern="^(draft|active|paused|archived)$")
    is_active: Optional[bool] = None
    trigger_type: Optional[str] = Field(default=None, max_length=64)
    tags: Optional[List[str]] = None
    nodes: Optional[List[WorkflowNodeSchema]] = None
    edges: Optional[List[WorkflowEdgeSchema]] = None


class WorkflowSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    status: str
    is_active: bool
    version: int
    trigger_type: str
    tags: List[str]
    node_count: int = 0
    edge_count: int = 0
    last_execution_status: Optional[str] = None
    last_execution_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class WorkflowDetailResponse(WorkflowSummaryResponse):
    nodes: List[WorkflowNodeSchema]
    edges: List[WorkflowEdgeSchema]


class WorkflowValidationResponse(BaseModel):
    valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    execution_order: List[str] = Field(default_factory=list)
