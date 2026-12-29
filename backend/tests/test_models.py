from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import build_engine
from app.models import Lead, LeadAnalysis, LeadStatus, LeadTemperature, NotificationLog, NotificationStatus


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_alembic_migration_creates_expected_tables(tmp_path):
    db_file = tmp_path / "alembic_test.db"
    db_url = f"sqlite:///{db_file}"

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(alembic_cfg, "head")

    engine = build_engine(db_url)
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert {"leads", "lead_analyses", "notification_logs"}.issubset(tables)

    command.downgrade(alembic_cfg, "base")
    inspector = inspect(engine)
    assert "leads" not in inspector.get_table_names()


def test_lead_relationships_and_constraints(tmp_path):
    db_file = tmp_path / "models_test.db"
    db_url = f"sqlite:///{db_file}"

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = build_engine(db_url)
    with Session(engine) as session:
        lead = Lead(
            name="Alice Smith",
            email="alice@acme.com",
            phone="+1-555-0100",
            company="Acme Corp",
            message="Interested in enterprise pricing.",
            status=LeadStatus.NEW.value,
        )
        session.add(lead)
        session.flush()

        analysis = LeadAnalysis(
            lead_id=lead.id,
            temperature=LeadTemperature.HOT.value,
            summary="Enterprise buyer inquiring about pricing.",
            recommended_action="Schedule a demo within 24 hours.",
        )
        log = NotificationLog(
            lead_id=lead.id,
            provider="resend",
            status=NotificationStatus.ACCEPTED.value,
            provider_message_id="msg_123",
        )
        session.add_all([analysis, log])
        session.commit()
        session.refresh(lead)

        assert len(lead.analyses) == 1
        assert len(lead.notifications) == 1

        # Invalid status violates check constraint
        bad_lead = Lead(
            name="Bob",
            email="bob@example.com",
            message="Hello",
            status="InvalidStatus",
        )
        session.add(bad_lead)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Deleting lead cascades to analyses and notification logs
        session.delete(lead)
        session.commit()
        assert session.query(LeadAnalysis).count() == 0
        assert session.query(NotificationLog).count() == 0
