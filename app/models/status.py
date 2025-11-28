"""
Status Tracking Models
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from enum import Enum


class StatusType(str, Enum):
    """All possible status types in the workflow"""
    DRAFT = "Draft"
    STARTED = "Started"
    REVIEWED = "Reviewed"
    APPROVED = "Approved"
    SENT_FOR_SIGNATURE = "Sent for Signature"
    SIGNED_BY_CLIENT = "Signed by Client"
    SIGNED_BY_BAIRESDEV = "Signed by BairesDev"
    COMPLETED = "Completed"
    EXPIRED = "Expired"
    CANCELLED = "Cancelled"


# Define valid status transitions
STATUS_TRANSITIONS = {
    StatusType.DRAFT: [StatusType.STARTED, StatusType.CANCELLED],
    StatusType.STARTED: [StatusType.REVIEWED, StatusType.CANCELLED],
    StatusType.REVIEWED: [StatusType.APPROVED, StatusType.STARTED, StatusType.CANCELLED],
    StatusType.APPROVED: [StatusType.SENT_FOR_SIGNATURE, StatusType.REVIEWED, StatusType.CANCELLED],
    StatusType.SENT_FOR_SIGNATURE: [StatusType.SIGNED_BY_CLIENT, StatusType.SIGNED_BY_BAIRESDEV, StatusType.CANCELLED],
    StatusType.SIGNED_BY_CLIENT: [StatusType.SIGNED_BY_BAIRESDEV, StatusType.COMPLETED, StatusType.CANCELLED],
    StatusType.SIGNED_BY_BAIRESDEV: [StatusType.SIGNED_BY_CLIENT, StatusType.COMPLETED, StatusType.CANCELLED],
    StatusType.COMPLETED: [StatusType.EXPIRED],
    StatusType.EXPIRED: [],
    StatusType.CANCELLED: [],
}


class StatusHistoryBase(BaseModel):
    """Base status history model"""
    sow_id: int = Field(..., description="Associated SOW ID")
    from_status: Optional[StatusType] = Field(None, description="Previous status")
    to_status: StatusType = Field(..., description="New status")
    changed_by: Optional[str] = Field(None, description="User who made the change")
    notes: Optional[str] = Field(None, description="Notes about the status change")
    
    model_config = ConfigDict(from_attributes=True)


class StatusHistoryCreate(StatusHistoryBase):
    """Model for creating a status history entry"""
    pass


class StatusHistoryInDB(StatusHistoryBase):
    """Status history as stored in database"""
    id: int
    changed_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class StatusHistoryResponse(StatusHistoryInDB):
    """Status history for API responses"""
    duration_in_status: Optional[str] = None  # Human readable duration
    
    model_config = ConfigDict(from_attributes=True)


class StatusTransition(BaseModel):
    """Represents a valid status transition"""
    from_status: StatusType
    to_status: StatusType
    is_valid: bool = True
    
    @classmethod
    def validate_transition(cls, from_status: StatusType, to_status: StatusType) -> "StatusTransition":
        """Check if a status transition is valid"""
        valid_next = STATUS_TRANSITIONS.get(from_status, [])
        is_valid = to_status in valid_next
        return cls(from_status=from_status, to_status=to_status, is_valid=is_valid)


class StatusSummary(BaseModel):
    """Summary of SOW statuses for dashboard"""
    status: StatusType
    count: int
    percentage: float = 0.0
    
    model_config = ConfigDict(from_attributes=True)


class WorkflowState(BaseModel):
    """Current state of a SOW in the workflow"""
    sow_id: int
    sow_number: str
    client_name: str
    current_status: StatusType
    last_updated: datetime
    days_in_current_status: int
    next_valid_statuses: List[StatusType]
    history: List[StatusHistoryResponse] = Field(default_factory=list)
    
    model_config = ConfigDict(from_attributes=True)
