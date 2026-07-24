import uuid
import datetime as dt

from sqlalchemy import Column, String, Text, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class Complaint(Base):
    """
    One row per customer complaint. Fields map 1:1 to the 'Log Customer
    Complaint' form on the left-hand side of the UI.
    """
    __tablename__ = "complaints"

    id = Column(String(36), primary_key=True, default=gen_uuid)

    # --- Customer / source info ---
    customer_name = Column(String(255))
    complaint_source = Column(String(100))       # e.g. Phone, Email, Portal
    complaint_channel = Column(String(100))       # e.g. Distributor, Pharmacy, Hospital
    date_received = Column(DateTime, default=dt.datetime.utcnow)

    # --- Product details ---
    product_name = Column(String(255))
    product_strength = Column(String(100))
    product_form = Column(String(100))            # e.g. Capsule, Tablet, API/FDF
    batch_number = Column(String(100))
    manufacturing_date = Column(String(50))
    expiry_date = Column(String(50))
    affected_quantity = Column(String(100))

    # --- Complaint details ---
    complaint_description = Column(Text)
    complaint_category = Column(String(100))      # e.g. Physical defect, Efficacy, Packaging
    defect_type = Column(String(150))

    # --- AI Copilot Risk Assessment (right pane, auto-populated) ---
    severity = Column(String(50))                  # Minor / Major / Critical
    priority = Column(String(50))
    risk_score = Column(String(20))
    next_action = Column(String(255))
    regulatory_reportable = Column(String(10))     # Yes/No
    ai_rationale = Column(Text)
    root_cause_suggestion = Column(Text)
    capa_recommendation = Column(Text)
    completeness_status = Column(Text)             # JSON string of missing fields
    duplicate_flag = Column(Text)                  # JSON string of possible duplicates
    ai_summary = Column(Text)

    status = Column(String(50), default="Draft")   # Draft / Submitted / Under Investigation / Closed

    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)

    messages = relationship("ChatMessage", back_populates="complaint", cascade="all, delete-orphan")


class ChatMessage(Base):
    """
    Copilot chat transcript, linked to a complaint/session so context
    (edits, clarifications) can be preserved across turns.
    """
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id"))
    role = Column(String(20))          # user | assistant | tool
    content = Column(Text)
    tool_name = Column(String(100), nullable=True)
    tool_payload = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    complaint = relationship("Complaint", back_populates="messages")
