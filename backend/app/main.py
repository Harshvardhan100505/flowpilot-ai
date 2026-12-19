from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ai, analytics, auth, executions, integrations, knowledge, workflows
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import SlidingWindowRateLimiter
from app.database.seed import seed_demo_environment
from app.database.session import Base, SessionLocal, engine
from app.models import entities  # noqa: F401
from app.models.entities import Execution, Workflow
from app.workflow_engine.executor import run_workflow_execution

logger = get_logger("flowpilot.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.DEBUG)
    # Ensure schema exists in local/dev runs when Alembic wasn't invoked separately
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        admin = seed_demo_environment(db)
        # Execute the real demo workflow once on clean install so dashboard reflects real execution data
        if admin and db.query(Execution).filter(Execution.owner_id == admin.id).count() == 0:
            demo_wf = (
                db.query(Workflow)
                .filter(
                    Workflow.owner_id == admin.id,
                    Workflow.name == "AI Customer Support Automation",
                )
                .first()
            )
            if demo_wf:
                await run_workflow_execution(
                    db=db,
                    owner_id=admin.id,
                    workflow=demo_wf,
                    input_payload={
                        "customer_email": "maya.patel@northstarlogistics.io",
                        "subject": "Urgent: duplicate charge on April enterprise invoice",
                        "message": "Our accounting team noticed we were charged twice for our Enterprise plan renewal. Please investigate urgently.",
                        "channel": "web_portal",
                    },
                    trigger_source="webhook",
                )
    except Exception as exc:
        logger.warning("Startup seeding encountered an issue", extra={"extra_fields": {"error": str(exc)}})
    finally:
        db.close()
    logger.info("FlowPilot AI backend started", extra={"extra_fields": {"env": settings.APP_ENV}})
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="FlowPilot AI API",
        description="Enterprise AI Workflow Automation Platform",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SlidingWindowRateLimiter)

    register_exception_handlers(app)

    prefix = settings.API_PREFIX
    app.include_router(auth.router, prefix=prefix)
    app.include_router(workflows.router, prefix=prefix)
    app.include_router(ai.router, prefix=prefix)
    app.include_router(executions.router, prefix=prefix)
    app.include_router(integrations.router, prefix=prefix)
    app.include_router(knowledge.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)

    @app.get("/health", tags=["Health"])
    @app.get("/api/health", tags=["Health"])
    def health():
        return {"status": "ok", "service": "FlowPilot AI", "env": settings.APP_ENV}

    return app


app = create_app()
