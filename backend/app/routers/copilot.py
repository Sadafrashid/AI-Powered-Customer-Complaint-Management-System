from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Complaint, ChatMessage
from app.schemas import CopilotChatRequest, CopilotChatResponse, ComplaintOut
from app.agent.graph import run_copilot

router = APIRouter(prefix="/api/copilot", tags=["copilot"])


def _get_or_create_complaint(db: Session, complaint_id: str | None) -> Complaint:
    if complaint_id:
        c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
        if c:
            return c
    c = Complaint(status="Draft")
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.post("/chat", response_model=CopilotChatResponse)
def copilot_chat(payload: CopilotChatRequest, db: Session = Depends(get_db)):
    """
    Tool 1 (Log Complaint) and Tool 2 (Edit Complaint) both flow through this
    single endpoint -- the LangGraph 'extract' node figures out from context
    whether the message is a brand-new complaint or a correction/update to
    an existing one.
    """
    complaint = _get_or_create_complaint(db, payload.complaint_id)

    db.add(ChatMessage(complaint_id=complaint.id, role="user", content=payload.message))

    result = run_copilot(db, complaint, source="chat", user_message=payload.message)

    db.add(ChatMessage(
        complaint_id=complaint.id,
        role="assistant",
        content=result["assistant_message"],
        tool_name="log_or_edit_complaint",
        tool_payload={"extracted": result.get("extracted_fields"), "risk": result.get("risk_fields")},
    ))
    db.commit()
    db.refresh(complaint)

    return CopilotChatResponse(
        complaint_id=complaint.id,
        assistant_message=result["assistant_message"],
        complaint=ComplaintOut.model_validate(complaint),
        tool_calls=[{
            "tool": "log_or_edit_complaint",
            "extracted_fields": result.get("extracted_fields", {}),
            "risk_fields": result.get("risk_fields", {}),
            "duplicates": result.get("duplicates", []),
        }],
    )


@router.get("/{complaint_id}/history")
def get_history(complaint_id: str, db: Session = Depends(get_db)):
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.complaint_id == complaint_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [
        {"role": m.role, "content": m.content, "tool_name": m.tool_name, "created_at": m.created_at}
        for m in msgs
    ]
