from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Complaint
from app.schemas import ComplaintOut

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


@router.post("", response_model=ComplaintOut)
def create_blank_complaint(db: Session = Depends(get_db)):
    """Creates a fresh, empty complaint record + copilot session."""
    c = Complaint(status="Draft")
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: str, db: Session = Depends(get_db)):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(404, "Complaint not found")
    return c


@router.get("", response_model=list[ComplaintOut])
def list_complaints(db: Session = Depends(get_db)):
    return db.query(Complaint).order_by(Complaint.created_at.desc()).limit(100).all()


@router.patch("/{complaint_id}", response_model=ComplaintOut)
def manual_patch_complaint(complaint_id: str, payload: dict, db: Session = Depends(get_db)):
    """
    Allows the left-hand form to still be edited by hand if the user wants
    to tweak a field directly (not part of the mandatory AI-only workflow,
    but useful for QA reviewers finalizing a record before submission).
    """
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(404, "Complaint not found")
    for k, v in payload.items():
        if hasattr(c, k):
            setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


@router.post("/{complaint_id}/submit", response_model=ComplaintOut)
def submit_complaint(complaint_id: str, db: Session = Depends(get_db)):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(404, "Complaint not found")
    c.status = "Submitted"
    db.commit()
    db.refresh(c)
    return c
