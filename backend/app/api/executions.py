import json
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.entities import Execution, User, Workflow
from app.schemas.execution import (
    DemoSupportWebhookRequest,
    ExecutionDetailResponse,
    ExecutionSummaryResponse,
    RunExecutionRequest,
)
from app.services.audit_service import record_audit_event
from app.workflow_engine.executor import run_workflow_execution

router = APIRouter(prefix="/executions", tags=["Executions"])


@router.post("/run", response_model=ExecutionDetailResponse)
async def run_execution(
    payload: RunExecutionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == payload.workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise NotFoundError("Workflow not found.")

    execution = await run_workflow_execution(
        db=db,
        owner_id=current_user.id,
        workflow=workflow,
        input_payload=payload.input_payload,
        trigger_source=payload.trigger_source,
    )
    record_audit_event(
        db,
        "execution.run",
        "execution",
        current_user.id,
        execution.id,
        {"workflow_id": workflow.id, "status": execution.status},
    )
    return ExecutionDetailResponse.model_validate(execution)


@router.get("", response_model=List[ExecutionSummaryResponse])
def list_executions(
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    workflow_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Execution).filter(Execution.owner_id == current_user.id)
    if status and status.lower() != "all":
        query = query.filter(Execution.status == status.lower())
    if workflow_id:
        query = query.filter(Execution.workflow_id == workflow_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (Execution.workflow_name_snapshot.ilike(pattern))
            | (Execution.id.ilike(pattern))
            | (Execution.trigger_source.ilike(pattern))
        )
    executions = query.order_by(Execution.created_at.desc()).limit(limit).all()
    return [ExecutionSummaryResponse.model_validate(ex) for ex in executions]


@router.get("/{execution_id}", response_model=ExecutionDetailResponse)
def get_execution(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    execution = (
        db.query(Execution)
        .filter(Execution.id == execution_id, Execution.owner_id == current_user.id)
        .first()
    )
    if not execution:
        raise NotFoundError("Execution not found.")
    return ExecutionDetailResponse.model_validate(execution)


@router.get("/{execution_id}/report")
def download_execution_report(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    execution = (
        db.query(Execution)
        .filter(Execution.id == execution_id, Execution.owner_id == current_user.id)
        .first()
    )
    if not execution:
        raise NotFoundError("Execution not found.")
    detail = ExecutionDetailResponse.model_validate(execution).model_dump(mode="json")
    return Response(
        content=json.dumps(detail, indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="flowpilot-execution-{execution.id[:8]}.json"'
        },
    )


@router.post("/{execution_id}/retry", response_model=ExecutionDetailResponse)
async def retry_execution(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    original = (
        db.query(Execution)
        .filter(Execution.id == execution_id, Execution.owner_id == current_user.id)
        .first()
    )
    if not original:
        raise NotFoundError("Execution not found.")
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == original.workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise NotFoundError("Parent workflow no longer exists.")

    retried = await run_workflow_execution(
        db=db,
        owner_id=current_user.id,
        workflow=workflow,
        input_payload=original.input_payload or {},
        trigger_source="retry",
        retry_of_execution_id=original.id,
    )
    record_audit_event(
        db,
        "execution.retry",
        "execution",
        current_user.id,
        retried.id,
        {"retry_of": original.id, "status": retried.status},
    )
    return ExecutionDetailResponse.model_validate(retried)


@router.post("/demo/support-webhook", response_model=ExecutionDetailResponse)
async def trigger_demo_support_webhook(
    payload: DemoSupportWebhookRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(
            Workflow.owner_id == current_user.id,
            Workflow.name == "AI Customer Support Automation",
        )
        .first()
    )
    if not workflow:
        raise NotFoundError("Demo workflow 'AI Customer Support Automation' was not found.")

    execution = await run_workflow_execution(
        db=db,
        owner_id=current_user.id,
        workflow=workflow,
        input_payload=payload.model_dump(),
        trigger_source="webhook",
    )
    return ExecutionDetailResponse.model_validate(execution)
