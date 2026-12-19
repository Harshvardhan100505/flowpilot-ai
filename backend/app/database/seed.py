from sqlalchemy.orm import Session

from app.ai.workflow_generator import build_demo_support_workflow_blueprint
from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import hash_password
from app.knowledge.chunker import chunk_text
from app.knowledge.embedder import generate_embeddings_sync
from app.knowledge.vector_store import rebuild_owner_faiss_index
from app.models.entities import (
    Customer,
    Integration,
    KnowledgeChunk,
    KnowledgeDocument,
    User,
    Workflow,
    WorkflowEdge,
    WorkflowNode,
)

logger = get_logger("flowpilot.seed")

SAMPLE_REFUND_POLICY = """FlowPilot Cloud - Customer Refund & SLA Policy (2026)

1. Refund Eligibility
Customers on Standard and Growth plans may request a full refund within 30 calendar days of their initial subscription purchase. Enterprise annual contracts follow pro-rata credit terms specified in the signed Order Form.

2. Duplicate Charges & Billing Incidents
Any reported duplicate charge or unauthorized invoice is classified as HIGH priority. Finance and Billing Support must acknowledge the ticket within 1 hour and issue a reversal confirmation within 2 business days.

3. Service Level Agreements (SLA)
- High Priority (Production Outage, Security Incident, Double Billing): First response <= 15 minutes for Enterprise, <= 1 hour for Growth.
- Medium Priority (Refund Requests, API Rate Errors, Bugs): First response <= 4 business hours.
- Low Priority (General How-To, Feature Requests, Documentation Questions): First response <= 1 business day.

4. Account Lockout & SSO Issues
Enterprise customers locked out of SSO/SAML login must verify identity with their registered workspace owner email before Support resets MFA tokens.
"""

SAMPLE_TECHNICAL_RUNBOOK = """FlowPilot Cloud - Technical Support Troubleshooting Runbook

API Rate Limits (HTTP 429)
- Standard tier: 60 requests/minute.
- Growth tier: 300 requests/minute.
- Enterprise tier: 1,500 requests/minute.
Advise customers to implement exponential backoff with jitter and inspect the Retry-After response header.

Webhook Delivery Failures
Webhooks retry up to 5 times with exponential backoff (1m, 5m, 15m, 1h, 6h). Verify the target URL uses HTTPS, returns HTTP 2xx within 10 seconds, and validates the X-FlowPilot-Signature header.

Data Export & Privacy Requests
GDPR/CCPA data export requests are fulfilled within 5 business days via encrypted download link sent to the workspace administrator email.
"""


def seed_owner_defaults(db: Session, owner: User) -> None:
    """Seed initial integrations, sample customers, knowledge docs, and demo workflow idempotently."""
    # 1. Integrations
    default_integrations = [
        {
            "provider": "openai",
            "name": "OpenAI LLM",
            "description": "Powers natural language workflow generation, classification, summarization, and embeddings.",
            "status": "connected" if get_settings().OPENAI_API_KEY else "disconnected",
            "config_public": {"model": get_settings().OPENAI_MODEL, "base_url": get_settings().OPENAI_BASE_URL},
        },
        {
            "provider": "postgresql",
            "name": "Customer Directory DB",
            "description": "Primary parameterized PostgreSQL database for safe customer profile lookups.",
            "status": "connected",
            "config_public": {"use_application_db": True, "read_only_tools": True},
        },
        {
            "provider": "webhook",
            "name": "Inbound Support Webhook",
            "description": "Receives structured customer support tickets to trigger automated triage workflows.",
            "status": "connected",
            "config_public": {"endpoint_path": "/api/webhooks/support", "method": "POST"},
        },
        {
            "provider": "email",
            "name": "Support Email Provider",
            "description": "Sends notifications via SMTP when configured, or clearly labeled Mock Mode for local development.",
            "status": "mock_ready" if not get_settings().SMTP_HOST else "configured",
            "config_public": {
                "mode": "smtp" if get_settings().SMTP_HOST else "mock",
                "from_email": get_settings().SMTP_FROM_EMAIL,
                "smtp_host": get_settings().SMTP_HOST,
                "smtp_port": get_settings().SMTP_PORT,
            },
        },
        {
            "provider": "rest_api",
            "name": "External REST API",
            "description": "Controlled outbound HTTP connector with SSRF protection and request timeouts.",
            "status": "disconnected",
            "config_public": {"base_url": ""},
        },
    ]

    for item in default_integrations:
        exists = (
            db.query(Integration)
            .filter(
                Integration.owner_id == owner.id,
                Integration.provider == item["provider"],
                Integration.name == item["name"],
            )
            .first()
        )
        if not exists:
            db.add(
                Integration(
                    owner_id=owner.id,
                    provider=item["provider"],
                    name=item["name"],
                    description=item["description"],
                    status=item["status"],
                    config_public=item["config_public"],
                )
            )
    db.commit()

    # 2. Sample Customers
    if db.query(Customer).filter(Customer.owner_id == owner.id).count() == 0:
        customers = [
            Customer(
                owner_id=owner.id,
                email="maya.patel@northstarlogistics.io",
                full_name="Maya Patel",
                company="Northstar Logistics",
                plan_tier="Enterprise",
                account_status="active",
                lifetime_value=84000.0,
                open_tickets=1,
                notes="Strategic enterprise account; SSO enabled; dedicated CSM.",
            ),
            Customer(
                owner_id=owner.id,
                email="alex.chen@brightcart.com",
                full_name="Alex Chen",
                company="BrightCart Commerce",
                plan_tier="Growth",
                account_status="active",
                lifetime_value=19200.0,
                open_tickets=2,
                notes="Heavy webhook API consumer. Escalate billing issues rapidly.",
            ),
            Customer(
                owner_id=owner.id,
                email="elena.rostova@helioshealth.org",
                full_name="Elena Rostova",
                company="Helios Health",
                plan_tier="Enterprise",
                account_status="active",
                lifetime_value=125000.0,
                open_tickets=0,
                notes="Compliance-sensitive customer; requires clear audit trails.",
            ),
            Customer(
                owner_id=owner.id,
                email="jordan.brooks@pixelcraft.co",
                full_name="Jordan Brooks",
                company="PixelCraft Studio",
                plan_tier="Standard",
                account_status="active",
                lifetime_value=2400.0,
                open_tickets=0,
                notes="Self-serve workspace.",
            ),
        ]
        db.add_all(customers)
        db.commit()

    # 3. Knowledge Base Documents
    if db.query(KnowledgeDocument).filter(KnowledgeDocument.owner_id == owner.id).count() == 0:
        docs = [
            ("Customer_Refund_and_SLA_Policy.txt", SAMPLE_REFUND_POLICY),
            ("Technical_Support_Runbook.txt", SAMPLE_TECHNICAL_RUNBOOK),
        ]
        for filename, content in docs:
            chunks = chunk_text(content, chunk_size=700, chunk_overlap=120)
            vectors, model_name = generate_embeddings_sync(chunks)
            doc = KnowledgeDocument(
                owner_id=owner.id,
                filename=filename,
                content_type="text/plain",
                file_size_bytes=len(content.encode("utf-8")),
                chunk_count=len(chunks),
                embedding_model=model_name,
                status="indexed",
            )
            db.add(doc)
            db.flush()
            for idx, (ch_text, vec) in enumerate(zip(chunks, vectors)):
                db.add(
                    KnowledgeChunk(
                        owner_id=owner.id,
                        document_id=doc.id,
                        chunk_index=idx,
                        content=ch_text,
                        token_estimate=max(len(ch_text.split()), 1),
                        metadata_json={"source": filename, "chunk_index": idx},
                        embedding_json=vec,
                    )
                )
        db.commit()
        rebuild_owner_faiss_index(db, owner.id)

    # 4. Demo Workflow: AI Customer Support Automation
    existing_wf = (
        db.query(Workflow)
        .filter(Workflow.owner_id == owner.id, Workflow.name == "AI Customer Support Automation")
        .first()
    )
    if not existing_wf:
        bp = build_demo_support_workflow_blueprint()
        wf = Workflow(
            owner_id=owner.id,
            name=bp["name"],
            description=bp["description"],
            status="active",
            is_active=True,
            version=1,
            trigger_type=bp["trigger_type"],
            tags=bp["tags"],
        )
        db.add(wf)
        db.flush()
        for nd in bp["nodes"]:
            db.add(
                WorkflowNode(
                    workflow_id=wf.id,
                    node_key=nd["id"],
                    node_type=nd["type"],
                    label=nd["label"],
                    position_x=nd["position_x"],
                    position_y=nd["position_y"],
                    config=nd["config"],
                    input_mapping=nd["input_mapping"],
                    output_mapping=nd["output_mapping"],
                )
            )
        for ed in bp["edges"]:
            db.add(
                WorkflowEdge(
                    workflow_id=wf.id,
                    edge_key=ed["id"],
                    source_node_key=ed["source"],
                    target_node_key=ed["target"],
                    source_handle=ed.get("source_handle"),
                    target_handle=ed.get("target_handle"),
                    condition_label=ed.get("condition_label"),
                )
            )
        db.commit()
        logger.info("Seeded demo workflow 'AI Customer Support Automation'", extra={"extra_fields": {"owner_id": owner.id}})


def seed_demo_environment(db: Session) -> User | None:
    settings = get_settings()
    if not settings.SEED_DEMO_DATA:
        return None
    admin = db.query(User).filter(User.email == settings.DEMO_ADMIN_EMAIL.lower()).first()
    if not admin:
        admin = User(
            email=settings.DEMO_ADMIN_EMAIL.lower(),
            full_name="FlowPilot Admin",
            hashed_password=hash_password(settings.DEMO_ADMIN_PASSWORD),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        logger.info("Created default demo admin user", extra={"extra_fields": {"email": admin.email}})
    seed_owner_defaults(db, admin)
    return admin
