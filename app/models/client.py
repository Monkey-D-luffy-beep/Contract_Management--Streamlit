"""
Client Data Models
"""

from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import Optional, List
from datetime import datetime


class ClientBase(BaseModel):
    """Base client model"""
    name: str = Field(..., min_length=1, max_length=255, description="Client company name")
    contact_name: Optional[str] = Field(None, description="Primary contact name")
    contact_email: Optional[str] = Field(None, description="Primary contact email")
    industry: Optional[str] = Field(None, description="Industry sector")
    notes: Optional[str] = Field(None, description="Additional notes")
    
    model_config = ConfigDict(from_attributes=True)


class ClientCreate(ClientBase):
    """Model for creating a new client"""
    pass


class ClientUpdate(BaseModel):
    """Model for updating an existing client"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    industry: Optional[str] = None
    notes: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class ClientInDB(ClientBase):
    """Client model as stored in database"""
    id: int
    created_at: datetime
    updated_at: datetime
    is_active: bool = True
    
    model_config = ConfigDict(from_attributes=True)


class ClientResponse(ClientInDB):
    """Client model for API responses"""
    active_sow_count: int = 0
    total_sow_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


class ClientWithSOWs(ClientResponse):
    """Client with associated SOWs"""
    # Note: SOWResponse is imported at runtime to avoid circular imports
    # Use forward reference with string annotation
    sows: List["SOWResponse"] = Field(default_factory=list)
    
    model_config = ConfigDict(from_attributes=True)


# Import for type checking only - avoid circular imports
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.models.sow import SOWResponse
