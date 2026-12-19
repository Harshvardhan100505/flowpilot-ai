import ipaddress
import socket
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import decrypt_secret_dict, encrypt_secret_dict
from app.models.entities import Integration


def validate_outbound_url(url: str) -> str:
    """Block unsafe schemes and SSRF targets unless explicitly allowed in dev."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise AppError(f"Unsupported URL scheme '{parsed.scheme}'. Only http/https are allowed.")
    if not parsed.hostname:
        raise AppError("URL must include a valid hostname.")

    settings = get_settings()
    if settings.ALLOW_PRIVATE_NETWORK_REQUESTS:
        return url.strip()

    hostname = parsed.hostname.lower()
    if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1", "metadata.google.internal"):
        raise AppError("Outbound requests to loopback or cloud metadata hosts are blocked.")

    try:
        infos = socket.getaddrinfo(hostname, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise AppError("Outbound requests to private/internal IP ranges are blocked.")
    except socket.gaierror:
        # DNS resolution failure will surface cleanly when the HTTP client attempts the request
        pass

    return url.strip()


def serialize_integration(integration: Integration) -> Dict[str, Any]:
    secrets = decrypt_secret_dict(integration.encrypted_secrets)
    return {
        "id": integration.id,
        "provider": integration.provider,
        "name": integration.name,
        "description": integration.description,
        "status": integration.status,
        "config_public": integration.config_public or {},
        "has_secrets": bool(secrets),
        "secret_keys_configured": sorted(secrets.keys()),
        "last_tested_at": integration.last_tested_at,
        "last_success_at": integration.last_success_at,
        "last_error": integration.last_error,
        "usage_count": integration.usage_count,
        "created_at": integration.created_at,
        "updated_at": integration.updated_at,
    }


def upsert_integration(
    db: Session,
    owner_id: str,
    provider: str,
    name: str,
    description: str,
    config_public: Dict[str, Any],
    secrets: Dict[str, Any],
) -> Integration:
    existing = (
        db.query(Integration)
        .filter(
            Integration.owner_id == owner_id,
            Integration.provider == provider,
            Integration.name == name,
        )
        .first()
    )
    if existing:
        existing.description = description
        existing.config_public = {**(existing.config_public or {}), **(config_public or {})}
        if secrets:
            current = decrypt_secret_dict(existing.encrypted_secrets)
            merged = {**current, **{k: v for k, v in secrets.items() if v not in (None, "")}}
            existing.encrypted_secrets = encrypt_secret_dict(merged)
        db.commit()
        db.refresh(existing)
        return existing

    clean_secrets = {k: v for k, v in (secrets or {}).items() if v not in (None, "")}
    integration = Integration(
        owner_id=owner_id,
        provider=provider,
        name=name,
        description=description,
        status="configured" if (clean_secrets or config_public) else "disconnected",
        config_public=config_public or {},
        encrypted_secrets=encrypt_secret_dict(clean_secrets) if clean_secrets else None,
    )
    db.add(integration)
    db.commit()
    db.refresh(integration)
    return integration


def get_owner_openai_key(db: Session, owner_id: str) -> Optional[str]:
    settings = get_settings()
    if settings.OPENAI_API_KEY:
        return settings.OPENAI_API_KEY.strip()
    integration = (
        db.query(Integration)
        .filter(Integration.owner_id == owner_id, Integration.provider == "openai")
        .first()
    )
    if integration:
        secrets = decrypt_secret_dict(integration.encrypted_secrets)
        key = str(secrets.get("api_key") or "").strip()
        if key:
            return key
    return None


def increment_integration_usage(db: Session, owner_id: str, provider: str) -> None:
    integration = (
        db.query(Integration)
        .filter(Integration.owner_id == owner_id, Integration.provider == provider)
        .first()
    )
    if integration:
        integration.usage_count = (integration.usage_count or 0) + 1
        db.add(integration)


async def test_integration_connection(db: Session, integration: Integration) -> Tuple[bool, str, bool, Dict[str, Any]]:
    """Honest connection test for each integration provider."""
    now = datetime.now(timezone.utc)
    cfg = integration.config_public or {}
    secrets = decrypt_secret_dict(integration.encrypted_secrets)
    settings = get_settings()
    connected = False
    mock_mode = False
    details: Dict[str, Any] = {}
    message = ""

    try:
        if integration.provider == "openai":
            api_key = str(secrets.get("api_key") or settings.OPENAI_API_KEY or "").strip()
            base_url = str(cfg.get("base_url") or settings.OPENAI_BASE_URL).rstrip("/")
            if not api_key:
                message = "No OpenAI API key configured. Add an API key to test connectivity."
            else:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(f"{base_url}/models", headers={"Authorization": f"Bearer {api_key}"})
                if resp.status_code == 200:
                    connected = True
                    model_count = len(resp.json().get("data", []))
                    message = f"Connected to OpenAI API ({model_count} models accessible)."
                    details = {"model_count": model_count, "base_url": base_url}
                else:
                    message = f"OpenAI API returned HTTP {resp.status_code}."
                    details = {"status_code": resp.status_code}

        elif integration.provider == "rest_api":
            url = str(cfg.get("base_url") or "").strip()
            if not url:
                message = "Base URL is required to test the REST API integration."
            else:
                safe_url = validate_outbound_url(url)
                headers = {}
                if secrets.get("api_key"):
                    headers["Authorization"] = f"Bearer {secrets['api_key']}"
                async with httpx.AsyncClient(timeout=8.0) as client:
                    resp = await client.get(safe_url, headers=headers)
                connected = resp.status_code < 500
                message = f"Endpoint responded with HTTP {resp.status_code}."
                details = {"status_code": resp.status_code, "url": safe_url}

        elif integration.provider == "postgresql":
            dsn = str(secrets.get("connection_string") or "").strip()
            use_app_db = bool(cfg.get("use_application_db", False))
            if use_app_db:
                target_dsn = settings.DATABASE_URL
            elif dsn:
                target_dsn = dsn
            else:
                target_dsn = ""

            if not target_dsn:
                message = "No PostgreSQL connection string configured."
            else:
                eng = create_engine(target_dsn, pool_pre_ping=True)
                try:
                    with eng.connect() as conn:
                        conn.execute(text("SELECT 1"))
                    connected = True
                    message = "Successfully executed SELECT 1 against database."
                    details = {"dialect": eng.dialect.name}
                finally:
                    eng.dispose()

        elif integration.provider == "webhook":
            endpoint = str(cfg.get("endpoint_path") or "/api/webhooks/support").strip()
            has_secret = bool(secrets.get("webhook_secret"))
            connected = True
            message = f"Inbound webhook endpoint '{endpoint}' is ready."
            details = {"endpoint": endpoint, "signature_secret_configured": has_secret}

        elif integration.provider == "email":
            mode = str(cfg.get("mode") or "mock").lower()
            if mode == "mock":
                connected = True
                mock_mode = True
                message = "Mock Email Provider ready (LOCAL DEV ONLY: emails are logged, not delivered externally)."
                details = {"mode": "mock", "delivered_externally": False}
            else:
                host = str(cfg.get("smtp_host") or settings.SMTP_HOST).strip()
                port = int(cfg.get("smtp_port") or settings.SMTP_PORT or 587)
                if not host:
                    message = "SMTP host is required when email mode is set to 'smtp'."
                else:
                    import smtplib
                    with smtplib.SMTP(host, port, timeout=10) as server:
                        server.noop()
                    connected = True
                    message = f"Connected to SMTP server {host}:{port}."
                    details = {"mode": "smtp", "host": host, "port": port}
        else:
            message = f"Unsupported provider: {integration.provider}"
    except Exception as exc:
        connected = False
        message = f"Connection test failed: {exc}"

    integration.last_tested_at = now
    if connected:
        integration.status = "connected" if not mock_mode else "mock_ready"
        integration.last_success_at = now
        integration.last_error = None
    else:
        integration.status = "error"
        integration.last_error = message[:500]
    db.commit()
    db.refresh(integration)
    return connected, message, mock_mode, details
