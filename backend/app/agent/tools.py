"""
Tool functions the LangGraph agent calls. Each tool is a plain Python
function (not decorated with @tool) because we invoke them explicitly as
graph nodes rather than via LLM function-calling -- this keeps the flow
deterministic and easy to demo/debug, while the *content* of each tool's
output is produced by the Groq LLM.
"""
import json
from typing import Optional
from sqlalchemy.orm import Session

from app.groq_client import chat_json
from app.models import Complaint
from app.agent import prompts


def _complaint_to_dict(c: Optional[Complaint]) -> dict:
    if c is None:
        return {}
    fields = [
        "customer_name", "complaint_source", "complaint_channel", "product_name",
        "product_strength", "product_form", "batch_number", "manufacturing_date",
        "expiry_date", "affected_quantity", "complaint_description",
        "complaint_category", "defect_type",
    ]
    return {f: getattr(c, f) for f in fields if getattr(c, f, None)}


def extract_fields_from_chat(existing: Optional[Complaint], user_message: str) -> dict:
    """Tool 1 & 2: Log Complaint / Edit Complaint via natural language."""
    existing_json = json.dumps(_complaint_to_dict(existing), indent=2)
    user_prompt = prompts.CHAT_EXTRACTION_USER_TEMPLATE.format(
        existing_json=existing_json, user_message=user_message
    )
    return chat_json(prompts.EXTRACTION_SYSTEM_PROMPT, user_prompt)


def extract_fields_from_document(existing: Optional[Complaint], document_text: str) -> dict:
    """Tool 3: Document extraction (PDF/email)."""
    existing_json = json.dumps(_complaint_to_dict(existing), indent=2)
    user_prompt = prompts.DOCUMENT_EXTRACTION_USER_TEMPLATE.format(
        existing_json=existing_json, document_text=document_text
    )
    # Documents can be longer/messier -> use the stronger model for reliability
    return chat_json(prompts.EXTRACTION_SYSTEM_PROMPT, user_prompt, use_strong_model=True)


def run_risk_assessment(complaint: Complaint) -> dict:
    """AI Copilot risk-assessment panel: severity, next action, CAPA, etc."""
    complaint_json = json.dumps(_complaint_to_dict(complaint), indent=2)
    user_prompt = prompts.RISK_USER_TEMPLATE.format(complaint_json=complaint_json)
    return chat_json(prompts.RISK_ASSESSMENT_SYSTEM_PROMPT, user_prompt, use_strong_model=True)


def generate_chat_reply(complaint: Complaint, updated_fields: dict, risk: dict) -> str:
    """Short natural-language confirmation message back to the user."""
    from app.groq_client import chat_text
    context = json.dumps({
        "updated_fields": updated_fields,
        "risk_assessment": risk,
        "current_record": _complaint_to_dict(complaint),
    }, indent=2)
    return chat_text(prompts.CHAT_REPLY_SYSTEM_PROMPT, context)


def check_duplicates(db: Session, complaint: Complaint) -> list:
    """Bonus: Duplicate Complaint Detection.

    Simple heuristic: same product_name + batch_number combination on a
    different complaint id. In production this could be a vector-similarity
    search over complaint_description embeddings.
    """
    if not complaint.product_name or not complaint.batch_number:
        return []
    matches = (
        db.query(Complaint)
        .filter(
            Complaint.id != complaint.id,
            Complaint.product_name == complaint.product_name,
            Complaint.batch_number == complaint.batch_number,
        )
        .all()
    )
    return [
        {"complaint_id": m.id, "customer_name": m.customer_name, "status": m.status}
        for m in matches
    ]
