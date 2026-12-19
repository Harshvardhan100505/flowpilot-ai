import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Isolate test environment before importing app
_tmp_dir = tempfile.mkdtemp(prefix="flowpilot_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-flowpilot-ci-32bytes"
os.environ["OPENAI_API_KEY"] = ""
os.environ["SEED_DEMO_DATA"] = "true"
os.environ["STORAGE_DIR"] = _tmp_dir
os.environ["ALLOW_LOCAL_EMBEDDING_FALLBACK"] = "true"
os.environ["ALLOW_MOCK_EMAIL"] = "true"

from app.core.config import get_settings

get_settings.cache_clear()

from app.database.session import Base, get_db
from app.main import create_app


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        os.environ["DATABASE_URL"],
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(test_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c


def register_and_login(client: TestClient, email: str, password: str = "StrongPass!123", name: str = "Test User") -> dict:
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "full_name": name},
    )
    if resp.status_code == 409:
        resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code in (200, 201), resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
