import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.db.session import Base, build_engine, get_db
from app.main import app
from app.services.ai_service import GeminiAIService, get_ai_service
from app.services.email_service import ResendEmailService, get_email_service


@pytest.fixture()
def db_session(tmp_path):
    db_file = tmp_path / "test_app.db"
    engine = build_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    offline_settings = Settings(
        _env_file=None,
        GEMINI_API_KEY="",
        RESEND_API_KEY="",
        NOTIFICATION_EMAIL="",
    )
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_ai_service] = lambda: GeminiAIService(
        settings=offline_settings
    )
    app.dependency_overrides[get_email_service] = lambda: ResendEmailService(
        settings=offline_settings
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
