from typing import Optional, List, Any, Dict
from pydantic import BaseModel


class ComplaintOut(BaseModel):
    id: str
    customer_name: Optional[str] = None
    complaint_source: Optional[str] = None
    complaint_channel: Optional[str] = None
    product_name: Optional[str] = None
    product_strength: Optional[str] = None
    product_form: Optional[str] = None
    batch_number: Optional[str] = None
    manufacturing_date: Optional[str] = None
    expiry_date: Optional[str] = None
    affected_quantity: Optional[str] = None
    complaint_description: Optional[str] = None
    complaint_category: Optional[str] = None
    defect_type: Optional[str] = None

    severity: Optional[str] = None
    priority: Optional[str] = None
    risk_score: Optional[str] = None
    next_action: Optional[str] = None
    regulatory_reportable: Optional[str] = None
    ai_rationale: Optional[str] = None
    root_cause_suggestion: Optional[str] = None
    capa_recommendation: Optional[str] = None
    completeness_status: Optional[str] = None
    duplicate_flag: Optional[str] = None
    ai_summary: Optional[str] = None
    status: Optional[str] = None

    class Config:
        from_attributes = True


class CopilotChatRequest(BaseModel):
    complaint_id: Optional[str] = None
    message: str


class CopilotChatResponse(BaseModel):
    complaint_id: str
    assistant_message: str
    complaint: ComplaintOut
    tool_calls: List[Dict[str, Any]] = []
