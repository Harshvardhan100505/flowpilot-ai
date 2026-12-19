import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import mask_sensitive_data
from app.models.entities import Execution, ExecutionLog, ExecutionStep, Workflow, WorkflowEdge, WorkflowNode
from app.schemas.workflow import (
    WorkflowDefinitionSchema,
    WorkflowEdgeSchema,
    WorkflowNodeSchema,
)
from app.workflow_engine.node_handlers import execute_node
from app.workflow_engine.validator import validate_workflow_definition


def _add_log(
    db: Session,
    execution_id: str,
    level: str,
    message: str,
    node_key: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    db.add(
        ExecutionLog(
            execution_id=execution_id,
            node_key=node_key,
            level=level,
            message=message[:1000],
            metadata_json=mask_sensitive_data(metadata or {}),
        )
    )
    db.commit()


def _workflow_to_definition(workflow: Workflow) -> WorkflowDefinitionSchema:
    return WorkflowDefinitionSchema(
        name=workflow.name,
        description=workflow.description,
        trigger_type=workflow.trigger_type,
        tags=workflow.tags or [],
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
            )
            for n in workflow.nodes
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
            for e in workflow.edges
        ],
    )


async def run_workflow_execution(
    db: Session,
    owner_id: str,
    workflow: Workflow,
    input_payload: Dict[str, Any],
    trigger_source: str = "manual",
    retry_of_execution_id: Optional[str] = None,
) -> Execution:
    settings = get_settings()
    definition = _workflow_to_definition(workflow)
    valid, errors, warnings, order = validate_workflow_definition(definition)
    if not valid:
        raise AppError(
            "Workflow failed validation and cannot be executed.",
            status_code=422,
            code="invalid_workflow",
            details={"errors": errors, "warnings": warnings},
        )

    now = datetime.now(timezone.utc)
    execution = Execution(
        owner_id=owner_id,
        workflow_id=workflow.id,
        workflow_name_snapshot=workflow.name,
        trigger_source=trigger_source,
        status="running",
        input_payload=mask_sensitive_data(input_payload),
        retry_of_execution_id=retry_of_execution_id,
        started_at=now,
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)

    _add_log(
        db,
        execution.id,
        "INFO",
        f"Started execution for workflow '{workflow.name}' (trigger={trigger_source}).",
        metadata={"execution_order": order, "retry_of": retry_of_execution_id},
    )

    node_by_key: Dict[str, WorkflowNode] = {n.node_key: n for n in workflow.nodes}
    incoming_edges: Dict[str, List[WorkflowEdge]] = {n.node_key: [] for n in workflow.nodes}
    for edge in workflow.edges:
        incoming_edges.setdefault(edge.target_node_key, []).append(edge)

    context: Dict[str, Any] = {"input": input_payload}
    branch_results: Dict[str, str] = {}
    node_status: Dict[str, str] = {}
    overall_start = time.monotonic()
    failed_error: Optional[str] = None
    last_output: Dict[str, Any] = {}

    # Reset node statuses for visual feedback on canvas
    for n in workflow.nodes:
        n.status = "idle"
        n.last_error = None
    db.commit()

    for step_idx, node_key in enumerate(order, start=1):
        node = node_by_key[node_key]
        in_edges = incoming_edges.get(node_key, [])

        # Determine if this node should be skipped due to conditional branch filtering
        if in_edges:
            any_edge_active = False
            for edge in in_edges:
                src_status = node_status.get(edge.source_node_key, "skipped")
                if src_status != "succeeded":
                    continue
                if edge.condition_label:
                    branch_choice = branch_results.get(edge.source_node_key)
                    if branch_choice is not None and edge.condition_label.lower() != branch_choice.lower():
                        continue
                any_edge_active = True
                break
            if not any_edge_active:
                node_status[node_key] = "skipped"
                node.status = "skipped"
                db.add(
                    ExecutionStep(
                        execution_id=execution.id,
                        node_key=node.node_key,
                        node_type=node.node_type,
                        node_label=node.label,
                        step_order=step_idx,
                        status="skipped",
                        started_at=datetime.now(timezone.utc),
                        ended_at=datetime.now(timezone.utc),
                        duration_ms=0.0,
                    )
                )
                db.commit()
                _add_log(db, execution.id, "INFO", f"Skipped node '{node.label}' (inactive branch).", node.node_key)
                continue

        # Check global execution timeout
        elapsed_total = time.monotonic() - overall_start
        if elapsed_total > settings.MAX_EXECUTION_SECONDS:
            failed_error = f"Workflow exceeded maximum execution timeout ({settings.MAX_EXECUTION_SECONDS}s)."
            node_status[node_key] = "failed"
            node.status = "failed"
            node.last_error = failed_error
            _add_log(db, execution.id, "ERROR", failed_error, node.node_key)
            break

        step_start_dt = datetime.now(timezone.utc)
        step_t0 = time.monotonic()
        step = ExecutionStep(
            execution_id=execution.id,
            node_key=node.node_key,
            node_type=node.node_type,
            node_label=node.label,
            step_order=step_idx,
            status="running",
            input_data=mask_sensitive_data(node.config or {}),
            started_at=step_start_dt,
        )
        node.status = "running"
        db.add(step)
        db.commit()

        node_timeout = min(
            float((node.config or {}).get("timeout_seconds", settings.DEFAULT_NODE_TIMEOUT_SECONDS)),
            settings.MAX_EXECUTION_SECONDS,
        )

        try:
            output = await asyncio.wait_for(
                execute_node(db, owner_id, node, context, input_payload),
                timeout=node_timeout,
            )
            dur_ms = round((time.monotonic() - step_t0) * 1000.0, 2)
            masked_output = mask_sensitive_data(output)
            step.status = "succeeded"
            step.output_data = masked_output
            step.ended_at = datetime.now(timezone.utc)
            step.duration_ms = dur_ms

            node.status = "succeeded"
            node.last_error = None
            node_status[node_key] = "succeeded"
            context[node_key] = output
            last_output = masked_output

            if node.node_type == "conditional_branch":
                branch_results[node_key] = str(output.get("branch", "false"))

            db.commit()
            _add_log(
                db,
                execution.id,
                "INFO",
                f"Node '{node.label}' succeeded in {dur_ms}ms.",
                node.node_key,
                metadata={"duration_ms": dur_ms, "node_type": node.node_type},
            )

        except asyncio.TimeoutError:
            dur_ms = round((time.monotonic() - step_t0) * 1000.0, 2)
            err_msg = f"Node '{node.label}' timed out after {node_timeout}s."
            step.status = "failed"
            step.error_message = err_msg
            step.ended_at = datetime.now(timezone.utc)
            step.duration_ms = dur_ms
            node.status = "failed"
            node.last_error = err_msg
            node_status[node_key] = "failed"
            failed_error = err_msg
            db.commit()
            _add_log(db, execution.id, "ERROR", err_msg, node.node_key)
            break

        except Exception as exc:
            dur_ms = round((time.monotonic() - step_t0) * 1000.0, 2)
            err_msg = str(getattr(exc, "message", exc))
            step.status = "failed"
            step.error_message = err_msg[:1000]
            step.ended_at = datetime.now(timezone.utc)
            step.duration_ms = dur_ms
            node.status = "failed"
            node.last_error = err_msg[:1000]
            node_status[node_key] = "failed"
            failed_error = err_msg[:1000]
            db.commit()
            _add_log(db, execution.id, "ERROR", f"Node '{node.label}' failed: {err_msg}", node.node_key)
            break

    total_duration_ms = round((time.monotonic() - overall_start) * 1000.0, 2)
    execution.ended_at = datetime.now(timezone.utc)
    execution.duration_ms = total_duration_ms
    if failed_error:
        execution.status = "failed"
        execution.error_message = failed_error
        _add_log(db, execution.id, "ERROR", f"Execution failed after {total_duration_ms}ms: {failed_error}")
    else:
        execution.status = "succeeded"
        execution.output_payload = last_output
        _add_log(db, execution.id, "INFO", f"Execution succeeded in {total_duration_ms}ms.")

    db.commit()
    db.refresh(execution)
    return execution
