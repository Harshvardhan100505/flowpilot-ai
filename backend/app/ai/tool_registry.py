from typing import Any, Callable, Coroutine, Dict, List, Optional, Set

import httpx
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.ai.llm_client import OpenAIClient
from app.core.exceptions import AppError, ForbiddenError
from app.core.security import decrypt_secret_dict
from app.integrations.email_provider import send_email_message
from app.integrations.service import (
    get_owner_openai_key,
    increment_integration_usage,
    validate_outbound_url,
)
from app.knowledge.embedder import generate_embeddings
from app.knowledge.vector_store import search_owner_knowledge
from app.models.entities import Customer, Integration


ToolFunc = Callable[[Session, str, Dict[str, Any]], Coroutine[Any, Any, Dict[str, Any]]]


class RegisteredTool:
    def __init__(
        self,
        name: str,
        description: str,
        parameters_schema: Dict[str, Any],
        permission: str,
        handler: ToolFunc,
    ):
        self.name = name
        self.description = description
        self.parameters_schema = parameters_schema
        self.permission = permission
        self.handler = handler

    def to_openai_spec(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters_schema,
            },
        }


async def _tool_http_request(db: Session, owner_id: str, args: Dict[str, Any]) -> Dict[str, Any]:
    url = str(args.get("url") or "").strip()
    if not url:
        raise AppError("http_request requires a 'url' argument.")
    safe_url = validate_outbound_url(url)
    method = str(args.get("method") or "GET").upper()
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        raise AppError(f"HTTP method '{method}' is not permitted.")

    headers = args.get("headers") if isinstance(args.get("headers"), dict) else {}
    json_body = args.get("body") if isinstance(args.get("body"), (dict, list)) else None
    timeout = min(float(args.get("timeout_seconds", 10.0)), 25.0)

    increment_integration_usage(db, owner_id, "rest_api")
    db.commit()

    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.request(method, safe_url, headers=headers, json=json_body)
    try:
        parsed_body: Any = resp.json()
    except ValueError:
        parsed_body = resp.text[:2000]

    return {
        "status_code": resp.status_code,
        "ok": resp.is_success,
        "url": safe_url,
        "method": method,
        "body": parsed_body,
    }


async def _tool_customer_lookup(db: Session, owner_id: str, args: Dict[str, Any]) -> Dict[str, Any]:
    email = str(args.get("email") or "").strip().lower()
    if not email:
        raise AppError("customer_lookup requires an 'email' argument.")

    increment_integration_usage(db, owner_id, "postgresql")
    db.commit()

    customer = (
        db.query(Customer)
        .filter(Customer.owner_id == owner_id, Customer.email.ilike(email))
        .first()
    )
    if not customer:
        return {"found": False, "email": email, "customer": None}

    return {
        "found": True,
        "customer": {
            "id": customer.id,
            "email": customer.email,
            "full_name": customer.full_name,
            "company": customer.company,
            "plan_tier": customer.plan_tier,
            "account_status": customer.account_status,
            "lifetime_value": customer.lifetime_value,
            "open_tickets": customer.open_tickets,
            "notes": customer.notes,
        },
    }


async def _tool_db_search(db: Session, owner_id: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """Safe parameterized search across the user's customer records and knowledge chunks."""
    query = str(args.get("query") or "").strip()
    source = str(args.get("source") or "all").lower()
    limit = min(max(int(args.get("limit", 5)), 1), 15)
    if not query:
        raise AppError("db_search requires a 'query' argument.")

    increment_integration_usage(db, owner_id, "postgresql")
    db.commit()

    result: Dict[str, Any] = {"query": query, "customers": [], "knowledge_matches": []}

    if source in ("all", "customers"):
        pattern = f"%{query}%"
        customers = (
            db.query(Customer)
            .filter(
                Customer.owner_id == owner_id,
                or_(
                    Customer.email.ilike(pattern),
                    Customer.full_name.ilike(pattern),
                    Customer.company.ilike(pattern),
                    Customer.plan_tier.ilike(pattern),
                ),
            )
            .limit(limit)
            .all()
        )
        result["customers"] = [
            {
                "id": c.id,
                "email": c.email,
                "full_name": c.full_name,
                "company": c.company,
                "plan_tier": c.plan_tier,
                "account_status": c.account_status,
            }
            for c in customers
        ]

    if source in ("all", "knowledge"):
        api_key = get_owner_openai_key(db, owner_id)
        vectors, model_name = await generate_embeddings([query], api_key_override=api_key)
        if vectors:
            hits, backend = search_owner_knowledge(db, owner_id, vectors[0], model_name, top_k=limit)
            result["knowledge_matches"] = hits
            result["vector_backend"] = backend
            result["embedding_model"] = model_name

    return result


async def _tool_text_summarize(db: Session, owner_id: str, args: Dict[str, Any]) -> Dict[str, Any]:
    text = str(args.get("text") or "").strip()
    if not text:
        raise AppError("text_summarize requires a 'text' argument.")
    api_key = get_owner_openai_key(db, owner_id)
    client = OpenAIClient(api_key=api_key)
    increment_integration_usage(db, owner_id, "openai")
    db.commit()

    resp = await client.chat_completion(
        messages=[
            {"role": "system", "content": "Summarize the provided text concisely in 2-4 clear sentences."},
            {"role": "user", "content": text[:6000]},
        ],
        temperature=0.1,
    )
    summary = resp["choices"][0]["message"].get("content", "").strip()
    return {"summary": summary, "model": client.model}


async def _tool_classify_issue(db: Session, owner_id: str, args: Dict[str, Any]) -> Dict[str, Any]:
    text = str(args.get("text") or "").strip()
    labels = args.get("labels") or ["Low", "Medium", "High"]
    if not text:
        raise AppError("classify_issue requires a 'text' argument.")
    api_key = get_owner_openai_key(db, owner_id)
    client = OpenAIClient(api_key=api_key)
    increment_integration_usage(db, owner_id, "openai")
    db.commit()

    parsed = await client.generate_json(
        system_prompt=(
            "You are an enterprise support triage classifier. Return strict JSON with keys: "
            "priority (one of " + ", ".join(labels) + "), category (string), sentiment (string), "
            "reasoning (string), suggested_response (string)."
        ),
        user_prompt=text[:6000],
        temperature=0.1,
    )
    priority = str(parsed.get("priority") or "Medium")
    if priority not in labels:
        priority = "Medium"
    return {
        "priority": priority,
        "category": str(parsed.get("category") or "general"),
        "sentiment": str(parsed.get("sentiment") or "neutral"),
        "reasoning": str(parsed.get("reasoning") or ""),
        "suggested_response": str(parsed.get("suggested_response") or ""),
        "model": client.model,
    }


async def _tool_send_email(db: Session, owner_id: str, args: Dict[str, Any]) -> Dict[str, Any]:
    to_email = str(args.get("to") or "").strip()
    subject = str(args.get("subject") or "FlowPilot AI Notification").strip()
    body = str(args.get("body") or "").strip()
    if not to_email or not body:
        raise AppError("send_email requires 'to' and 'body' arguments.")

    email_int = (
        db.query(Integration)
        .filter(Integration.owner_id == owner_id, Integration.provider == "email")
        .first()
    )
    cfg = email_int.config_public if email_int else {"mode": "mock"}
    secrets = decrypt_secret_dict(email_int.encrypted_secrets) if email_int else {}

    increment_integration_usage(db, owner_id, "email")
    db.commit()

    return send_email_message(
        to_email=to_email,
        subject=subject,
        body=body,
        config_public=cfg,
        secrets=secrets,
    )


TOOL_REGISTRY: Dict[str, RegisteredTool] = {
    "http_request": RegisteredTool(
        name="http_request",
        description="Execute a controlled outbound HTTP request (GET/POST/PUT/PATCH/DELETE) with SSRF checks and timeout.",
        parameters_schema={
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Target HTTP/HTTPS URL"},
                "method": {"type": "string", "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"]},
                "headers": {"type": "object"},
                "body": {"type": "object"},
            },
            "required": ["url"],
        },
        permission="network:outbound",
        handler=_tool_http_request,
    ),
    "customer_lookup": RegisteredTool(
        name="customer_lookup",
        description="Look up a customer profile by email from the authorized customer directory.",
        parameters_schema={
            "type": "object",
            "properties": {
                "email": {"type": "string", "description": "Customer email address"},
            },
            "required": ["email"],
        },
        permission="customers:read",
        handler=_tool_customer_lookup,
    ),
    "db_search": RegisteredTool(
        name="db_search",
        description="Run a safe parameterized search over customer profiles and/or knowledge base documents.",
        parameters_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query text"},
                "source": {"type": "string", "enum": ["all", "customers", "knowledge"]},
                "limit": {"type": "integer", "minimum": 1, "maximum": 15},
            },
            "required": ["query"],
        },
        permission="data:read",
        handler=_tool_db_search,
    ),
    "text_summarize": RegisteredTool(
        name="text_summarize",
        description="Summarize text using the configured LLM.",
        parameters_schema={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to summarize"},
            },
            "required": ["text"],
        },
        permission="ai:invoke",
        handler=_tool_text_summarize,
    ),
    "classify_issue": RegisteredTool(
        name="classify_issue",
        description="Classify a support issue priority (Low/Medium/High), category, sentiment, and suggested reply.",
        parameters_schema={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Support request text"},
                "labels": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["text"],
        },
        permission="ai:invoke",
        handler=_tool_classify_issue,
    ),
    "send_email": RegisteredTool(
        name="send_email",
        description="Send an email notification through the configured email integration (SMTP or labeled local mock).",
        parameters_schema={
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email"},
                "subject": {"type": "string", "description": "Email subject"},
                "body": {"type": "string", "description": "Plain-text email body"},
            },
            "required": ["to", "body"],
        },
        permission="notifications:send",
        handler=_tool_send_email,
    ),
}


def list_openai_tools(allowed: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    allowed_set: Optional[Set[str]] = set(allowed) if allowed is not None else None
    specs = []
    for name, tool in TOOL_REGISTRY.items():
        if allowed_set is not None and name not in allowed_set:
            continue
        specs.append(tool.to_openai_spec())
    return specs


async def execute_registered_tool(
    db: Session,
    owner_id: str,
    tool_name: str,
    arguments: Dict[str, Any],
    allowed_permissions: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    tool = TOOL_REGISTRY.get(tool_name)
    if not tool:
        raise ForbiddenError(f"Tool '{tool_name}' is not in the authorized tool registry.")
    if allowed_permissions is not None and tool.permission not in allowed_permissions:
        raise ForbiddenError(f"Missing permission '{tool.permission}' to execute '{tool_name}'.")
    return await tool.handler(db, owner_id, arguments)
