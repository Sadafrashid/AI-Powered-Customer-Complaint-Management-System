"""
LangGraph workflow for the AIVOA Copilot.

Graph shape:

    entry
      |
      v
  [extract]  -- Groq gemma2-9b-it: pulls structured fields out of the
      |          user's message (or document text) and merges them onto
      |          the existing complaint record.
      v
  [assess_risk]  -- Groq llama-3.3-70b-versatile: severity, next action,
      |              root cause hypothesis, CAPA suggestion, completeness.
      v
  [check_duplicates]  -- DB lookup on product+batch to flag possible dupes.
      |
      v
  [reply]  -- Groq gemma2-9b-it: short natural-language confirmation back
      |        to the user.
      v
     end

The same graph is reused for all three mandatory tools (log complaint, edit
complaint, document extraction) -- only the `source` / `document_text` in
the input state differs.
"""
from typing import Optional, TypedDict, Any, Dict, List
from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, END

from app.models import Complaint
from app.agent import tools


class CopilotState(TypedDict, total=False):
    db: Any
    complaint: Any                # SQLAlchemy Complaint instance (mutated in place)
    source: str                   # "chat" | "document"
    user_message: Optional[str]
    document_text: Optional[str]
    extracted_fields: Dict[str, Any]
    risk_fields: Dict[str, Any]
    duplicates: List[Dict[str, Any]]
    assistant_message: str


ALLOWED_FIELDS = {
    "customer_name", "complaint_source", "complaint_channel", "product_name",
    "product_strength", "product_form", "batch_number", "manufacturing_date",
    "expiry_date", "affected_quantity", "complaint_description",
    "complaint_category", "defect_type",
}

RISK_FIELDS = {
    "severity", "priority", "risk_score", "next_action", "regulatory_reportable",
    "ai_rationale", "root_cause_suggestion", "capa_recommendation",
    "completeness_status", "ai_summary",
}


def node_extract(state: CopilotState) -> CopilotState:
    complaint: Complaint = state["complaint"]
    if state["source"] == "document":
        fields = tools.extract_fields_from_document(complaint, state.get("document_text", ""))
    else:
        fields = tools.extract_fields_from_chat(complaint, state.get("user_message", ""))

    fields = {k: v for k, v in (fields or {}).items() if k in ALLOWED_FIELDS and v not in (None, "")}
    for k, v in fields.items():
        setattr(complaint, k, v)

    state["extracted_fields"] = fields
    return state


def node_assess_risk(state: CopilotState) -> CopilotState:
    complaint: Complaint = state["complaint"]
    risk = tools.run_risk_assessment(complaint)
    risk = {k: v for k, v in (risk or {}).items() if k in RISK_FIELDS}
    for k, v in risk.items():
        setattr(complaint, k, v)
    state["risk_fields"] = risk
    return state


def node_check_duplicates(state: CopilotState) -> CopilotState:
    db: Session = state["db"]
    complaint: Complaint = state["complaint"]
    dupes = tools.check_duplicates(db, complaint)
    import json
    complaint.duplicate_flag = json.dumps(dupes)
    state["duplicates"] = dupes
    return state


def node_reply(state: CopilotState) -> CopilotState:
    complaint: Complaint = state["complaint"]
    msg = tools.generate_chat_reply(complaint, state.get("extracted_fields", {}), state.get("risk_fields", {}))
    if state.get("duplicates"):
        msg += f"\n\n⚠️ Note: {len(state['duplicates'])} prior complaint(s) found for this same product/batch — possible recurring issue."
    state["assistant_message"] = msg
    return state


def build_graph():
    graph = StateGraph(CopilotState)
    graph.add_node("extract", node_extract)
    graph.add_node("assess_risk", node_assess_risk)
    graph.add_node("check_duplicates", node_check_duplicates)
    graph.add_node("reply", node_reply)

    graph.set_entry_point("extract")
    graph.add_edge("extract", "assess_risk")
    graph.add_edge("assess_risk", "check_duplicates")
    graph.add_edge("check_duplicates", "reply")
    graph.add_edge("reply", END)

    return graph.compile()


copilot_graph = build_graph()


def run_copilot(db: Session, complaint: Complaint, *, source: str,
                 user_message: Optional[str] = None,
                 document_text: Optional[str] = None) -> CopilotState:
    initial_state: CopilotState = {
        "db": db,
        "complaint": complaint,
        "source": source,
        "user_message": user_message,
        "document_text": document_text,
    }
    return copilot_graph.invoke(initial_state)
