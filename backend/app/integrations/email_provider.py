import smtplib
from email.message import EmailMessage
from typing import Any, Dict, Optional

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import get_logger

logger = get_logger("flowpilot.email")


def send_email_message(
    to_email: str,
    subject: str,
    body: str,
    config_public: Optional[Dict[str, Any]] = None,
    secrets: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Send an email via SMTP when configured, or explicitly labeled mock mode in local dev."""
    settings = get_settings()
    cfg = config_public or {}
    sec = secrets or {}

    mode = str(cfg.get("mode") or ("smtp" if (cfg.get("smtp_host") or settings.SMTP_HOST) else "mock")).lower()

    if mode == "mock":
        if not settings.ALLOW_MOCK_EMAIL:
            raise ServiceUnavailableError("Mock email provider is disabled in this environment.")
        logger.info(
            "MOCK EMAIL DELIVERY (not sent externally)",
            extra={"extra_fields": {"to": to_email, "subject": subject, "mode": "mock"}},
        )
        return {
            "status": "mock_sent",
            "delivery_mode": "mock",
            "delivered_externally": False,
            "notice": "MOCK_DELIVERY_LOCAL_DEV_ONLY: No external email was transmitted.",
            "recipient": to_email,
            "subject": subject,
            "body_preview": body[:300],
        }

    host = str(cfg.get("smtp_host") or settings.SMTP_HOST).strip()
    port = int(cfg.get("smtp_port") or settings.SMTP_PORT or 587)
    from_email = str(cfg.get("from_email") or settings.SMTP_FROM_EMAIL).strip()
    username = str(cfg.get("smtp_username") or settings.SMTP_USERNAME).strip()
    password = str(sec.get("smtp_password") or settings.SMTP_PASSWORD)
    use_tls = bool(cfg.get("use_tls", settings.SMTP_USE_TLS))

    if not host:
        raise ServiceUnavailableError("SMTP host is not configured for the email integration.")

    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            if use_tls:
                server.starttls()
            if username and password:
                server.login(username, password)
            server.send_message(msg)
        return {
            "status": "sent",
            "delivery_mode": "smtp",
            "delivered_externally": True,
            "recipient": to_email,
            "subject": subject,
            "smtp_host": host,
        }
    except Exception as exc:
        raise ServiceUnavailableError(f"SMTP delivery failed: {exc}") from exc
