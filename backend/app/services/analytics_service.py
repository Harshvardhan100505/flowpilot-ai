from datetime import datetime, timedelta, timezone
from typing import Dict

from sqlalchemy.orm import Session

from app.models.entities import Execution, Integration, KnowledgeDocument, Workflow


def compute_dashboard_analytics(db: Session, owner_id: str) -> Dict:
    workflows = db.query(Workflow).filter(Workflow.owner_id == owner_id).all()
    total_workflows = len(workflows)
    active_workflows = sum(1 for w in workflows if w.status == "active" and w.is_active)

    executions = (
        db.query(Execution)
        .filter(Execution.owner_id == owner_id)
        .order_by(Execution.created_at.desc())
        .all()
    )
    total_executions = len(executions)
    successful_executions = sum(1 for e in executions if e.status == "succeeded")
    failed_executions = sum(1 for e in executions if e.status == "failed")
    running_executions = sum(1 for e in executions if e.status in ("pending", "running"))

    completed_count = successful_executions + failed_executions
    success_rate_pct = round((successful_executions / completed_count) * 100.0, 1) if completed_count else 0.0

    durations = [e.duration_ms for e in executions if e.duration_ms is not None and e.duration_ms >= 0]
    avg_execution_duration_ms = round(sum(durations) / len(durations), 1) if durations else 0.0

    # Last 7 days trend computed strictly from DB records
    today = datetime.now(timezone.utc).date()
    buckets: Dict[str, Dict[str, int]] = {}
    for offset in range(6, -1, -1):
        d_str = (today - timedelta(days=offset)).isoformat()
        buckets[d_str] = {"succeeded": 0, "failed": 0}

    for ex in executions:
        if ex.created_at is None:
            continue
        d_str = ex.created_at.date().isoformat()
        if d_str in buckets:
            if ex.status == "succeeded":
                buckets[d_str]["succeeded"] += 1
            elif ex.status == "failed":
                buckets[d_str]["failed"] += 1

    execution_trend = []
    for d_str, counts in buckets.items():
        tot = counts["succeeded"] + counts["failed"]
        rate = round((counts["succeeded"] / tot) * 100.0, 1) if tot else 0.0
        execution_trend.append(
            {
                "date": d_str,
                "succeeded": counts["succeeded"],
                "failed": counts["failed"],
                "total": tot,
                "success_rate": rate,
            }
        )

    integrations = (
        db.query(Integration)
        .filter(Integration.owner_id == owner_id)
        .order_by(Integration.usage_count.desc(), Integration.name.asc())
        .all()
    )
    connected_integrations_count = sum(
        1 for i in integrations if i.status in ("connected", "mock_ready")
    )
    top_integrations = [
        {
            "name": i.name,
            "provider": i.provider,
            "status": i.status,
            "usage_count": i.usage_count,
        }
        for i in integrations[:6]
    ]

    knowledge_documents_count = (
        db.query(KnowledgeDocument).filter(KnowledgeDocument.owner_id == owner_id).count()
    )

    recent_activity = [
        {
            "execution_id": ex.id,
            "workflow_id": ex.workflow_id,
            "workflow_name": ex.workflow_name_snapshot,
            "status": ex.status,
            "trigger_source": ex.trigger_source,
            "duration_ms": ex.duration_ms,
            "created_at": ex.created_at,
        }
        for ex in executions[:10]
    ]

    return {
        "total_workflows": total_workflows,
        "active_workflows": active_workflows,
        "total_executions": total_executions,
        "successful_executions": successful_executions,
        "failed_executions": failed_executions,
        "running_executions": running_executions,
        "success_rate_pct": success_rate_pct,
        "avg_execution_duration_ms": avg_execution_duration_ms,
        "knowledge_documents_count": knowledge_documents_count,
        "connected_integrations_count": connected_integrations_count,
        "execution_trend": execution_trend,
        "top_integrations": top_integrations,
        "recent_activity": recent_activity,
    }
