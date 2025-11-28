"""
Statement of Work (SOW) Data Models
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Any
from datetime import date, datetime
from enum import Enum


class SOWStatus(str, Enum):
    """SOW Status in the workflow"""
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


class SOWProfile(BaseModel):
    """Rate card profile for a team member"""
    title: str = Field(..., description="Job title/role")
    hourly_rate: float = Field(..., ge=0, description="Hourly rate in USD")
    
    model_config = ConfigDict(from_attributes=True)


class SOWBase(BaseModel):
    """Base SOW model with common fields"""
    sow_number: str = Field(..., description="Sequential SOW number (e.g., '003')")
    client_name: str = Field(..., description="Client company name")
    provider_name: str = Field(default="BairesDev LLC", description="Service provider name")
    effective_date: date = Field(..., description="Start date of the agreement")
    end_date: Optional[date] = Field(None, description="End date of the agreement")
    minimum_engagement_months: int = Field(..., ge=1, description="Minimum engagement term in months")
    status: SOWStatus = Field(default=SOWStatus.DRAFT, description="Current status")
    profiles: List[SOWProfile] = Field(default_factory=list, description="Rate card profiles")
    scope: List[str] = Field(default_factory=list, description="Scope of work items")
    
    model_config = ConfigDict(from_attributes=True)


class SOWCreate(SOWBase):
    """Model for creating a new SOW"""
    client_id: Optional[int] = Field(None, description="Associated client ID")
    document_path: Optional[str] = Field(None, description="Path to source document")


class SOWUpdate(BaseModel):
    """Model for updating an existing SOW"""
    sow_number: Optional[str] = None
    effective_date: Optional[date] = None
    end_date: Optional[date] = None
    minimum_engagement_months: Optional[int] = None
    status: Optional[SOWStatus] = None
    profiles: Optional[List[SOWProfile]] = None
    scope: Optional[List[str]] = None
    
    model_config = ConfigDict(from_attributes=True)


class SOWInDB(SOWBase):
    """SOW model as stored in database"""
    id: int
    client_id: Optional[int] = None
    document_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    version: str = "1.0"
    previous_version_id: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)


class SOWResponse(SOWInDB):
    """SOW model for API responses"""
    days_until_expiry: Optional[int] = None
    is_expiring_soon: bool = False
    
    @classmethod
    def from_db(cls, sow: SOWInDB) -> "SOWResponse":
        """Create response from DB model with computed fields"""
        data = sow.model_dump()
        
        if sow.end_date:
            days_until = (sow.end_date - date.today()).days
            data["days_until_expiry"] = days_until
            data["is_expiring_soon"] = days_until <= 30
        
        return cls(**data)


class SOWChange(BaseModel):
    """Represents a single change between SOW versions"""
    field: str = Field(..., description="Field that changed")
    old_value: Any = Field(..., description="Previous value")
    new_value: Any = Field(..., description="New value")
    is_material: bool = Field(default=False, description="Whether this is a material change")
    
    model_config = ConfigDict(from_attributes=True)


class SOWComparison(BaseModel):
    """Result of comparing two SOW versions"""
    sow_a_id: int = Field(..., description="First SOW ID (older)")
    sow_b_id: int = Field(..., description="Second SOW ID (newer)")
    sow_a_number: str
    sow_b_number: str
    changes: List[SOWChange] = Field(default_factory=list)
    has_material_changes: bool = False
    summary: str = ""
    
    model_config = ConfigDict(from_attributes=True)


# Fields that are considered "material changes" requiring attention
MATERIAL_CHANGE_FIELDS = {
    "profiles",  # Rate changes
    "scope",     # Scope changes
    "minimum_engagement_months",
    "client_name",
    "provider_name"
}

# Fields that are expected to change between renewals
EXPECTED_CHANGE_FIELDS = {
    "sow_number",
    "effective_date", 
    "end_date",
    "status"
}
