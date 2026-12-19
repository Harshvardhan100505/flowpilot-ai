from typing import Any, Dict, List

import httpx
from sqlalchemy.orm import Session

from app.ai.llm_client import OpenAIClient
from app.ai.tool_registry import execute_registered_tool
from app.core.exceptions import AppError, ServiceUnavailableError
from app.core.security import decrypt_secret_dict
from app.integrations.email_provider import send_email_message
from app.integrations.service import (
    get_owner_openai_key,
    increment_integration_usage,
    validate_outbound_url,
)
from app.knowledge.embedder import generate_embeddings
from app.knowledge.vector_store import search_owner_knowledge
from app.models.entities import Integration, WorkflowNode
from app.schemas.workflow import NodeType
from app.workflow_engine.templates import lookup_path, render_template_value


def _rule_based_support_triage(text: str, labels: List[str]) -> Dict[str, Any]:
    """
    Deterministic keyword classifier used ONLY when a workflow node explicitly opts into
    allow_rule_based_fallback=True and no OpenAI key is configured. Clearly labeled as rule_based.
    """
    lower = text.lower()
    high_terms = ("outage", "down", "urgent", "critical", "breach", "security", "charged twice", "double charge", "production", "cannot login", "locked out")
    med_terms = ("refund", "invoice", "billing", "slow", "error", "bug", "failed", "delay", "upgrade", "cancel")

    if any(t in lower for t in high_terms):
        priority = "High"
        category = "incident_or_billing_urgent"
        reasoning = "Matched high-severity keyword indicators (rule-based fallback, no LLM key configured)."
    elif any(t in lower for t in med_terms):
        priority = "Medium"
        category = "billing_or_support"
        reasoning = "Matched standard support/billing keyword indicators (rule-based fallback, no LLM key configured)."
    else:
        priority = "Low"
        category = "general_inquiry"
        reasoning = "No high/medium severity keywords matched (rule-based fallback, no LLM key configured)."

    if priority not in labels:
        priority = labels[0] if labels else priority

    suggested = (
        f"Hello — thank you for contacting FlowPilot Support. We have classified your request as "
        f"{priority} priority under '{category}'. Our team is reviewing the details alongside our "
        f"current support policies and will follow up shortly."
    )
    return {
        "priority": priority,
        "category": category,
        "sentiment": "negative" if priority == "High" else "neutral",
        "reasoning": reasoning,
        "suggested_response": suggested,
        "classification_mode": "rule_based_local_fallback",
        "llm_invoked": False,
        "notice": "Configure OPENAI_API_KEY to enable live LLM classification.",
    }


def _evaluate_condition(actual: Any, operator: str, expected: Any) -> bool:
    op = (operator or "equals").lower()
    if op == "equals":
        return str(actual).strip().lower() == str(expected).strip().lower()
    if op == "not_equals":
        return str(actual).strip().lower() != str(expected).strip().lower()
    if op == "contains":
        return str(expected).strip().lower() in str(actual or "").lower()
    if op in ("gt", "gte", "lt", "lte"):
        try:
            a = float(actual)
            b = float(expected)
            if op == "gt":
                return a > b
            if op == "gte":
                return a >= b
            if op == "lt":
                return a < b
            if op == "lte":
                return a <= b
        except (TypeError, ValueError):
            return False
    if op == "exists":
        return actual is not None and actual != ""
    return False


async def execute_node(
    db: Session,
    owner_id: str,
    node: WorkflowNode,
    context: Dict[str, Any],
    input_payload: Dict[str, Any],
) -> Dict[str, Any]:
    cfg = render_template_value(node.config or {}, context)
    ntype = node.node_type

    if ntype == NodeType.TRIGGER.value:
        out = dict(input_payload)
        out["payload"] = input_payload
        out["trigger_type"] = cfg.get("trigger_type", "manual")
        return out

    if ntype == NodeType.DATA_TRANSFORMATION.value:
        mapping = cfg.get("mapping")
        if isinstance(mapping, dict) and mapping:
            return mapping
        return {"transformed": True, "input_snapshot": input_payload}

    if ntype == NodeType.DATABASE_QUERY.value:
        operation = str(cfg.get("operation") or "customer_lookup").lower()
        if operation == "customer_lookup":
            email = str(cfg.get("email") or input_payload.get("customer_email") or "").strip()
            if not email:
                raise AppError("Database Query (customer_lookup) requires an 'email' value.")
            return await execute_registered_tool(db, owner_id, "customer_lookup", {"email": email})
        if operation == "knowledge_search":
            query = str(cfg.get("query") or "").strip()
            top_k = int(cfg.get("top_k", 3))
            if not query:
                raise AppError("Database Query (knowledge_search) requires a 'query' value.")
            api_key = get_owner_openai_key(db, owner_id)
            vectors, model_name = await generate_embeddings([query], api_key_override=api_key)
            hits, backend = search_owner_knowledge(db, owner_id, vectors[0], model_name, top_k=top_k) if vectors else ([], "none")
            context_text = "\n\n".join(
                f"[{h['source_document']} | score={h['similarity_score']}] {h['content']}"
                for h in hits
            )
            return {
                "query": query,
                "results": hits,
                "count": len(hits),
                "vector_backend": backend,
                "embedding_model": model_name,
                "context_text": context_text,
            }
        if operation == "db_search":
            query = str(cfg.get("query") or "").strip()
            return await execute_registered_tool(
                db, owner_id, "db_search", {"query": query, "source": cfg.get("source", "all")}
            )
        raise AppError(f"Unsupported safe database operation '{operation}'. Raw SQL is prohibited.")

    if ntype == NodeType.API_REQUEST.value:
        url = str(cfg.get("url") or "").strip()
        if not url:
            raise AppError("API Request node requires a 'url'.")
        safe_url = validate_outbound_url(url)
        method = str(cfg.get("method") or "GET").upper()
        headers = cfg.get("headers") if isinstance(cfg.get("headers"), dict) else {}
        body = cfg.get("body") if isinstance(cfg.get("body"), (dict, list)) else None
        timeout = min(float(cfg.get("timeout_seconds", 10.0)), 25.0)
        increment_integration_usage(db, owner_id, "rest_api")
        db.commit()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.request(method, safe_url, headers=headers, json=body)
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError(f"API Request failed for {safe_url}: {exc}") from exc
        if resp.status_code >= 500:
            raise ServiceUnavailableError(f"Upstream API returned HTTP {resp.status_code} for {safe_url}.")
        try:
            resp_body: Any = resp.json()
        except ValueError:
            resp_body = resp.text[:2000]
        return {"status_code": resp.status_code, "ok": resp.is_success, "url": safe_url, "body": resp_body}

    if ntype == NodeType.AI_AGENT.value:
        task = str(cfg.get("task") or "classify").lower()
        text = str(cfg.get("text") or cfg.get("prompt") or "").strip()
        api_key = get_owner_openai_key(db, owner_id)
        allow_fallback = bool(cfg.get("allow_rule_based_fallback", False))

        if not api_key:
            if task == "classify" and allow_fallback:
                labels = cfg.get("labels") if isinstance(cfg.get("labels"), list) else ["Low", "Medium", "High"]
                return _rule_based_support_triage(text, labels)
            raise ServiceUnavailableError(
                "OpenAI API key is not configured for AI Agent node. "
                "Add OPENAI_API_KEY in backend env or Integrations."
            )

        client = OpenAIClient(api_key=api_key)
        increment_integration_usage(db, owner_id, "openai")
        db.commit()

        if task == "classify":
            labels = cfg.get("labels") if isinstance(cfg.get("labels"), list) else ["Low", "Medium", "High"]
            parsed = await client.generate_json(
                system_prompt=(
                    "Classify the request and return strict JSON with keys: "
                    f"priority (one of {', '.join(labels)}), category, sentiment, reasoning, suggested_response."
                ),
                user_prompt=f"{cfg.get('prompt', '')}\n\n{text}"[:6000],
            )
            priority = str(parsed.get("priority") or labels[0])
            if priority not in labels:
                priority = "Medium" if "Medium" in labels else labels[0]
            return {
                "priority": priority,
                "category": str(parsed.get("category") or "general"),
                "sentiment": str(parsed.get("sentiment") or "neutral"),
                "reasoning": str(parsed.get("reasoning") or ""),
                "suggested_response": str(parsed.get("suggested_response") or ""),
                "classification_mode": f"openai:{client.model}",
                "llm_invoked": True,
            }

        if task == "summarize":
            return await execute_registered_tool(db, owner_id, "text_summarize", {"text": text})

        resp = await client.chat_completion(
            messages=[
                {"role": "system", "content": str(cfg.get("system_prompt") or "You are an enterprise AI workflow step.")},
                {"role": "user", "content": f"{cfg.get('prompt', '')}\n\n{text}"[:6000]},
            ]
        )
        return {
            "response": resp["choices"][0]["message"].get("content", "").strip(),
            "model": client.model,
            "llm_invoked": True,
        }

    if ntype == NodeType.CONDITIONAL_BRANCH.value:
        field_path = str(cfg.get("field") or "").strip()
        operator = str(cfg.get("operator") or "equals")
        expected = cfg.get("value")
        actual = lookup_path(context, field_path)
        matched = _evaluate_condition(actual, operator, expected)
        return {
            "field": field_path,
            "actual": actual,
            "operator": operator,
            "expected": expected,
            "matched": matched,
            "branch": "true" if matched else "false",
        }

    if ntype == NodeType.NOTIFICATION.value:
        channel = str(cfg.get("channel") or "email").lower()
        if channel != "email":
            raise AppError(f"Unsupported notification channel '{channel}'.")
        to_email = str(cfg.get("to") or "").strip()
        subject = str(cfg.get("subject") or "FlowPilot Notification").strip()
        body = str(cfg.get("body") or "").strip()
        if not to_email or not body:
            raise AppError("Notification node requires 'to' and 'body'.")

        email_int = (
            db.query(Integration)
            .filter(Integration.owner_id == owner_id, Integration.provider == "email")
            .first()
        )
        int_cfg = email_int.config_public if email_int else {"mode": "mock"}
        secrets = decrypt_secret_dict(email_int.encrypted_secrets) if email_int else {}
        increment_integration_usage(db, owner_id, "email")
        db.commit()
        return send_email_message(
            to_email=to_email,
            subject=subject,
            body=body,
            config_public=int_cfg,
            secrets=secrets,
        )

    if ntype == NodeType.END.value:
        summary_fields = cfg.get("summary_fields") if isinstance(cfg.get("summary_fields"), list) else []
        summary = {field: lookup_path(context, field) for field in summary_fields}
        return {"completed": True, "summary": summary}

    raise AppError(f"Unknown node type '{ntype}'.")
