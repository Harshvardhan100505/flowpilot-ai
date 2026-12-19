from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.agent_engine import AIAgentEngine
from app.ai.tool_registry import TOOL_REGISTRY, execute_registered_tool
from app.ai.workflow_generator import generate_workflow_from_nl
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.entities import User
from app.schemas.ai import (
    AIChatRequest,
    AIChatResponse,
    ExecuteToolRequest,
    ExecuteToolResponse,
    GenerateWorkflowRequest,
    GenerateWorkflowResponse,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/ai", tags=["AI Engine"])


@router.get("/tools")
def list_tools(_current_user: User = Depends(get_current_user)):
    return {
        "tools": [
            {
                "name": t.name,
                "description": t.description,
                "permission": t.permission,
                "parameters": t.parameters_schema,
            }
            for t in TOOL_REGISTRY.values()
        ]
    }


@router.post("/generate-workflow", response_model=GenerateWorkflowResponse)
async def generate_workflow(
    payload: GenerateWorkflowRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await generate_workflow_from_nl(
        db=db,
        owner_id=current_user.id,
        prompt=payload.prompt,
        workflow_name=payload.workflow_name,
    )
    record_audit_event(
        db,
        "ai.generate_workflow",
        "workflow",
        current_user.id,
        details={"model": result["model_used"], "node_count": len(result["workflow"].nodes)},
    )
    return GenerateWorkflowResponse(**result)


@router.post("/chat", response_model=AIChatResponse)
async def ai_chat(
    payload: AIChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    engine = AIAgentEngine(db=db, owner_id=current_user.id)
    result = await engine.run(
        user_message=payload.message,
        context=payload.context,
        allowed_tools=payload.allowed_tools,
        use_knowledge_base=payload.use_knowledge_base,
        max_tool_steps=payload.max_tool_steps,
    )
    return AIChatResponse(**result)


@router.post("/execute-tool", response_model=ExecuteToolResponse)
async def execute_tool(
    payload: ExecuteToolRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await execute_registered_tool(
        db=db,
        owner_id=current_user.id,
        tool_name=payload.tool_name,
        arguments=payload.arguments,
    )
    record_audit_event(
        db,
        "ai.execute_tool",
        "tool",
        current_user.id,
        details={"tool_name": payload.tool_name},
    )
    is_mock = bool(isinstance(result, dict) and result.get("delivery_mode") == "mock")
    return ExecuteToolResponse(
        tool_name=payload.tool_name,
        status="succeeded",
        result=result,
        mock_operation=is_mock,
    )
