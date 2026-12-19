from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.ai.workflow_generator import build_demo_support_workflow_blueprint
from app.api.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.entities import Execution, User, Workflow, WorkflowEdge, WorkflowNode
from app.schemas.workflow import (
    WorkflowCreateRequest,
    WorkflowDefinitionSchema,
    WorkflowDetailResponse,
    WorkflowEdgeSchema,
    WorkflowNodeSchema,
    WorkflowSummaryResponse,
    WorkflowUpdateRequest,
    WorkflowValidationResponse,
)
from app.services.audit_service import record_audit_event
from app.workflow_engine.validator import validate_workflow_definition

router = APIRouter(prefix="/workflows", tags=["Workflows"])


def _serialize_summary(db: Session, wf: Workflow) -> WorkflowSummaryResponse:
    last_exec = (
        db.query(Execution)
        .filter(Execution.workflow_id == wf.id, Execution.owner_id == wf.owner_id)
        .order_by(Execution.created_at.desc())
        .first()
    )
    return WorkflowSummaryResponse(
        id=wf.id,
        name=wf.name,
        description=wf.description,
        status=wf.status,
        is_active=wf.is_active,
        version=wf.version,
        trigger_type=wf.trigger_type,
        tags=wf.tags or [],
        node_count=len(wf.nodes),
        edge_count=len(wf.edges),
        last_execution_status=last_exec.status if last_exec else None,
        last_execution_at=last_exec.created_at if last_exec else None,
        created_at=wf.created_at,
        updated_at=wf.updated_at,
    )


def _serialize_detail(db: Session, wf: Workflow) -> WorkflowDetailResponse:
    summary = _serialize_summary(db, wf)
    return WorkflowDetailResponse(
        **summary.model_dump(),
        nodes=[
            WorkflowNodeSchema(
                id=n.node_key,
                type=n.node_type,
                label=n.label,
                position_x=n.position_x,
                position_y=n.position_y,
                config=n.config or {},
                input_mapping=n.input_mapping or {},
                output_mapping=n.output_mapping or {},
                status=n.status,
                last_error=n.last_error,
            )
            for n in wf.nodes
        ],
        edges=[
            WorkflowEdgeSchema(
                id=e.edge_key,
                source=e.source_node_key,
                target=e.target_node_key,
                source_handle=e.source_handle,
                target_handle=e.target_handle,
                condition_label=e.condition_label,
            )
            for e in wf.edges
        ],
    )


def _replace_graph(db: Session, wf: Workflow, nodes: List[WorkflowNodeSchema], edges: List[WorkflowEdgeSchema]) -> None:
    db.query(WorkflowNode).filter(WorkflowNode.workflow_id == wf.id).delete()
    db.query(WorkflowEdge).filter(WorkflowEdge.workflow_id == wf.id).delete()
    db.flush()
    for n in nodes:
        db.add(
            WorkflowNode(
                workflow_id=wf.id,
                node_key=n.id,
                node_type=n.type.value,
                label=n.label,
                position_x=n.position_x,
                position_y=n.position_y,
                config=n.config,
                input_mapping=n.input_mapping,
                output_mapping=n.output_mapping,
                status=n.status or "idle",
                last_error=n.last_error,
            )
        )
    for e in edges:
        db.add(
            WorkflowEdge(
                workflow_id=wf.id,
                edge_key=e.id,
                source_node_key=e.source,
                target_node_key=e.target,
                source_handle=e.source_handle,
                target_handle=e.target_handle,
                condition_label=e.condition_label,
            )
        )


@router.get("/templates/support-demo")
def get_support_demo_template():
    return {
        "source": "prebuilt_template",
        "llm_generated": False,
        "workflow": build_demo_support_workflow_blueprint(),
    }


@router.post("/validate", response_model=WorkflowValidationResponse)
def validate_workflow_payload(
    definition: WorkflowDefinitionSchema,
    _current_user: User = Depends(get_current_user),
):
    valid, errors, warnings, order = validate_workflow_definition(definition)
    return WorkflowValidationResponse(
        valid=valid,
        errors=errors,
        warnings=warnings,
        execution_order=order,
    )


@router.get("", response_model=List[WorkflowSummaryResponse])
def list_workflows(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflows = (
        db.query(Workflow)
        .filter(Workflow.owner_id == current_user.id)
        .order_by(Workflow.updated_at.desc())
        .all()
    )
    return [_serialize_summary(db, wf) for wf in workflows]


@router.post("", response_model=WorkflowDetailResponse, status_code=status.HTTP_201_CREATED)
def create_workflow(
    payload: WorkflowCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wf = Workflow(
        owner_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        status=payload.status,
        is_active=payload.is_active,
        version=1,
        trigger_type=payload.trigger_type,
        tags=payload.tags,
    )
    db.add(wf)
    db.flush()
    _replace_graph(db, wf, payload.nodes, payload.edges)
    db.commit()
    db.refresh(wf)
    record_audit_event(db, "workflow.create", "workflow", current_user.id, wf.id, {"name": wf.name})
    return _serialize_detail(db, wf)


@router.get("/{workflow_id}", response_model=WorkflowDetailResponse)
def get_workflow(
    workflow_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wf = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not wf:
        raise NotFoundError("Workflow not found.")
    return _serialize_detail(db, wf)


@router.put("/{workflow_id}", response_model=WorkflowDetailResponse)
def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wf = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not wf:
        raise NotFoundError("Workflow not found.")

    if payload.name is not None:
        wf.name = payload.name.strip()
    if payload.description is not None:
        wf.description = payload.description.strip()
    if payload.status is not None:
        wf.status = payload.status
    if payload.is_active is not None:
        wf.is_active = payload.is_active
    if payload.trigger_type is not None:
        wf.trigger_type = payload.trigger_type
    if payload.tags is not None:
        wf.tags = payload.tags
    if payload.nodes is not None and payload.edges is not None:
        _replace_graph(db, wf, payload.nodes, payload.edges)
    elif payload.nodes is not None:
        _replace_graph(
            db,
            wf,
            payload.nodes,
            [
                WorkflowEdgeSchema(
                    id=e.edge_key,
                    source=e.source_node_key,
                    target=e.target_node_key,
                    source_handle=e.source_handle,
                    target_handle=e.target_handle,
                    condition_label=e.condition_label,
                )
                for e in wf.edges
            ],
        )

    wf.version = (wf.version or 1) + 1
    db.commit()
    db.refresh(wf)
    record_audit_event(db, "workflow.update", "workflow", current_user.id, wf.id, {"version": wf.version})
    return _serialize_detail(db, wf)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workflow(
    workflow_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wf = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not wf:
        raise NotFoundError("Workflow not found.")
    db.delete(wf)
    db.commit()
    record_audit_event(db, "workflow.delete", "workflow", current_user.id, workflow_id)
