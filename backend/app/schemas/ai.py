from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.workflow import WorkflowDefinitionSchema, WorkflowValidationResponse


class GenerateWorkflowRequest(BaseModel):
    prompt: str = Field(..., min_length=10, max_length=4000)
    workflow_name: Optional[str] = Field(default=None, max_length=255)


class GenerateWorkflowResponse(BaseModel):
    workflow: WorkflowDefinitionSchema
    validation: WorkflowValidationResponse
    model_used: str
    provider: str
    warnings: List[str] = Field(default_factory=list)


class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    context: Dict[str, Any] = Field(default_factory=dict)
    allowed_tools: Optional[List[str]] = None
    use_knowledge_base: bool = True
    max_tool_steps: int = Field(default=4, ge=1, le=8)


class ToolCallRecord(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    result: Any
    status: str


class AIChatResponse(BaseModel):
    reply: str
    model_used: str
    tool_calls: List[ToolCallRecord] = Field(default_factory=list)
    sources: List[Dict[str, Any]] = Field(default_factory=list)


class ExecuteToolRequest(BaseModel):
    tool_name: str = Field(..., min_length=1, max_length=64)
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ExecuteToolResponse(BaseModel):
    tool_name: str
    status: str
    result: Any
    mock_operation: bool = False
