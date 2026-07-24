"""
Unit tests for app.agent.tools.

These mock the Groq call (app.groq_client.chat_json / chat_text) so tests run
offline/deterministically and don't burn API quota. What we're actually
verifying is the *plumbing* around the LLM call: that new-complaint vs.
correction inputs merge onto the existing record correctly, and that the
duplicate-detection DB query behaves as expected.

Run with:  cd backend && pytest -q
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Complaint
from app.agent import tools


@pytest.fixture()
def db_session():
    """Fresh in-memory SQLite DB per test (fine for tests even though the app
    itself targets Postgres/MySQL — no external DB needed to run the suite)."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def test_extract_fields_from_chat_new_complaint(monkeypatch):
    """A fresh log-complaint message should populate fields from the LLM's JSON output."""
    fake_response = {
        "product_name": "Amoxicillin Capsules",
        "product_strength": "500 mg",
        "customer_name": "Apollo Pharmacy",
        "complaint_description": "Discolored capsules reported.",
    }
    monkeypatch.setattr(tools, "chat_json", lambda *a, **k: fake_response)

    result = tools.extract_fields_from_chat(
        existing=None,
        user_message="Apollo Pharmacy reported discolored capsules in Amoxicillin Capsules 500 mg.",
    )

    assert result["product_name"] == "Amoxicillin Capsules"
    assert result["product_strength"] == "500 mg"
    assert result["customer_name"] == "Apollo Pharmacy"


def test_extract_fields_from_chat_correction_only_returns_changed_field(monkeypatch, db_session):
    """A correction message ('ah sorry the batch number is X') should only touch
    the field(s) actually mentioned -- the graph layer (ALLOWED_FIELDS filter +
    setattr) relies on the LLM returning a partial dict, which we simulate here."""
    existing = Complaint(
        product_name="Amoxicillin Capsules",
        product_strength="500 mg",
        customer_name="Apollo Pharmacy",
    )
    db_session.add(existing)
    db_session.commit()

    fake_response = {"batch_number": "BMX240602", "affected_quantity": "48 capsules"}
    monkeypatch.setattr(tools, "chat_json", lambda *a, **k: fake_response)

    result = tools.extract_fields_from_chat(
        existing=existing,
        user_message="ah sorry the batch number is BMX240602 and affected quantity is 48 capsules",
    )

    assert result == fake_response
    # existing fields on the record itself are untouched by this call --
    # merging happens in graph.node_extract, not here.
    assert existing.product_name == "Amoxicillin Capsules"


def test_check_duplicates_finds_matching_product_and_batch(db_session):
    original = Complaint(
        product_name="Metformin Hydrochloride API",
        batch_number="MFH260712A",
        customer_name="Distributor A",
        status="Under Investigation",
    )
    new_one = Complaint(
        product_name="Metformin Hydrochloride API",
        batch_number="MFH260712A",
        customer_name="Distributor B",
    )
    db_session.add_all([original, new_one])
    db_session.commit()

    dupes = tools.check_duplicates(db_session, new_one)

    assert len(dupes) == 1
    assert dupes[0]["complaint_id"] == original.id
    assert dupes[0]["customer_name"] == "Distributor A"


def test_check_duplicates_no_match_for_different_batch(db_session):
    original = Complaint(product_name="Metformin Hydrochloride API", batch_number="MFH260712A")
    new_one = Complaint(product_name="Metformin Hydrochloride API", batch_number="DIFFERENT-BATCH")
    db_session.add_all([original, new_one])
    db_session.commit()

    dupes = tools.check_duplicates(db_session, new_one)

    assert dupes == []


def test_check_duplicates_skips_when_missing_product_or_batch(db_session):
    incomplete = Complaint(product_name="Metformin Hydrochloride API", batch_number=None)
    db_session.add(incomplete)
    db_session.commit()

    assert tools.check_duplicates(db_session, incomplete) == []
