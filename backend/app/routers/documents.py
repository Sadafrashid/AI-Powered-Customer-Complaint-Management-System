from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Complaint, ChatMessage
from app.schemas import CopilotChatResponse, ComplaintOut
from app.agent.graph import run_copilot
from app.utils.pdf_extract import extract_text_from_upload

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/extract", response_model=CopilotChatResponse)
async def extract_document(
    file: UploadFile = File(...),
    complaint_id: str | None = Form(None),
    db: Session = Depends(get_db),
):
    """
    Tool 3: Document Extraction. Accepts a PDF (or plain-text .eml/.txt) of a
    customer complaint email/letter, extracts structured fields, runs the
    same risk-assessment + duplicate-check pipeline as the chat tools, and
    returns the updated complaint record.
    """
    if complaint_id:
        complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    else:
        complaint = None
    if not complaint:
        complaint = Complaint(status="Draft")
        db.add(complaint)
        db.commit()
        db.refresh(complaint)

    raw = await file.read()
    document_text = extract_text_from_upload(file.filename, raw)

    db.add(ChatMessage(
        complaint_id=complaint.id, role="user",
        content=f"[Uploaded document: {file.filename}]",
    ))

    result = run_copilot(db, complaint, source="document", document_text=document_text)

    db.add(ChatMessage(
        complaint_id=complaint.id,
        role="assistant",
        content=result["assistant_message"],
        tool_name="document_extraction",
        tool_payload={"extracted": result.get("extracted_fields"), "risk": result.get("risk_fields")},
    ))
    db.commit()
    db.refresh(complaint)

    return CopilotChatResponse(
        complaint_id=complaint.id,
        assistant_message=result["assistant_message"],
        complaint=ComplaintOut.model_validate(complaint),
        tool_calls=[{
            "tool": "document_extraction",
            "extracted_fields": result.get("extracted_fields", {}),
            "risk_fields": result.get("risk_fields", {}),
            "duplicates": result.get("duplicates", []),
        }],
    )
