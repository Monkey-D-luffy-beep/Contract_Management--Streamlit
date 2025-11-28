"""
Database Repositories

Data access layer for CRUD operations on database models.
"""

from typing import List, Optional, Dict, Any
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_

from app.db.database import SOWModel, ClientModel, StatusHistoryModel, ReminderModel
from app.models.sow import SOWCreate, SOWUpdate, SOWInDB, SOWProfile, SOWStatus
from app.models.client import ClientCreate, ClientUpdate, ClientInDB
from app.models.status import StatusHistoryCreate, StatusHistoryInDB, StatusType


class ClientRepository:
    """Repository for Client operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, client: ClientCreate) -> ClientInDB:
        """Create a new client"""
        db_client = ClientModel(
            name=client.name,
            contact_name=client.contact_name,
            contact_email=client.contact_email,
            industry=client.industry,
            notes=client.notes
        )
        self.db.add(db_client)
        self.db.commit()
        self.db.refresh(db_client)
        return self._to_pydantic(db_client)
    
    def get_by_id(self, client_id: int) -> Optional[ClientInDB]:
        """Get client by ID"""
        db_client = self.db.query(ClientModel).filter(ClientModel.id == client_id).first()
        return self._to_pydantic(db_client) if db_client else None
    
    def get_by_name(self, name: str) -> Optional[ClientInDB]:
        """Get client by name"""
        db_client = self.db.query(ClientModel).filter(ClientModel.name == name).first()
        return self._to_pydantic(db_client) if db_client else None
    
    def get_all(self, skip: int = 0, limit: int = 100, active_only: bool = True) -> List[ClientInDB]:
        """Get all clients"""
        query = self.db.query(ClientModel)
        if active_only:
            query = query.filter(ClientModel.is_active == True)
        clients = query.offset(skip).limit(limit).all()
        return [self._to_pydantic(c) for c in clients]
    
    def update(self, client_id: int, client: ClientUpdate) -> Optional[ClientInDB]:
        """Update a client"""
        db_client = self.db.query(ClientModel).filter(ClientModel.id == client_id).first()
        if not db_client:
            return None
        
        update_data = client.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_client, field, value)
        
        self.db.commit()
        self.db.refresh(db_client)
        return self._to_pydantic(db_client)
    
    def delete(self, client_id: int) -> bool:
        """Soft delete a client"""
        db_client = self.db.query(ClientModel).filter(ClientModel.id == client_id).first()
        if not db_client:
            return False
        db_client.is_active = False
        self.db.commit()
        return True
    
    def get_or_create(self, name: str) -> ClientInDB:
        """Get existing client by name or create new one"""
        existing = self.get_by_name(name)
        if existing:
            return existing
        return self.create(ClientCreate(name=name))
    
    def _to_pydantic(self, db_client: ClientModel) -> ClientInDB:
        """Convert DB model to Pydantic model"""
        return ClientInDB(
            id=db_client.id,
            name=db_client.name,
            contact_name=db_client.contact_name,
            contact_email=db_client.contact_email,
            industry=db_client.industry,
            notes=db_client.notes,
            is_active=db_client.is_active,
            created_at=db_client.created_at,
            updated_at=db_client.updated_at
        )


class SOWRepository:
    """Repository for SOW operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, sow: SOWCreate) -> SOWInDB:
        """Create a new SOW"""
        # Convert profiles to dict for JSON storage
        profiles_data = [p.model_dump() for p in sow.profiles]
        
        db_sow = SOWModel(
            sow_number=sow.sow_number,
            client_id=sow.client_id,
            client_name=sow.client_name,
            provider_name=sow.provider_name,
            effective_date=sow.effective_date,
            end_date=sow.end_date,
            minimum_engagement_months=sow.minimum_engagement_months,
            status=sow.status.value,
            profiles=profiles_data,
            scope=sow.scope,
            document_path=sow.document_path
        )
        self.db.add(db_sow)
        self.db.commit()
        self.db.refresh(db_sow)
        return self._to_pydantic(db_sow)
    
    def get_by_id(self, sow_id: int) -> Optional[SOWInDB]:
        """Get SOW by ID"""
        db_sow = self.db.query(SOWModel).filter(SOWModel.id == sow_id).first()
        return self._to_pydantic(db_sow) if db_sow else None
    
    def get_by_number(self, sow_number: str) -> Optional[SOWInDB]:
        """Get SOW by number"""
        db_sow = self.db.query(SOWModel).filter(SOWModel.sow_number == sow_number).first()
        return self._to_pydantic(db_sow) if db_sow else None
    
    def get_by_client(self, client_name: str) -> List[SOWInDB]:
        """Get all SOWs for a client"""
        sows = self.db.query(SOWModel).filter(
            SOWModel.client_name == client_name
        ).order_by(desc(SOWModel.sow_number)).all()
        return [self._to_pydantic(s) for s in sows]
    
    def get_all(
        self, 
        skip: int = 0, 
        limit: int = 100,
        status: Optional[str] = None,
        client_name: Optional[str] = None
    ) -> List[SOWInDB]:
        """Get all SOWs with optional filters"""
        query = self.db.query(SOWModel)
        
        if status:
            query = query.filter(SOWModel.status == status)
        if client_name:
            query = query.filter(SOWModel.client_name == client_name)
        
        sows = query.order_by(desc(SOWModel.created_at)).offset(skip).limit(limit).all()
        return [self._to_pydantic(s) for s in sows]
    
    def update(self, sow_id: int, sow: SOWUpdate) -> Optional[SOWInDB]:
        """Update a SOW"""
        db_sow = self.db.query(SOWModel).filter(SOWModel.id == sow_id).first()
        if not db_sow:
            return None
        
        update_data = sow.model_dump(exclude_unset=True)
        
        # Handle profiles conversion
        if 'profiles' in update_data and update_data['profiles']:
            update_data['profiles'] = [p.model_dump() for p in update_data['profiles']]
        
        # Handle status enum
        if 'status' in update_data and update_data['status']:
            update_data['status'] = update_data['status'].value
        
        for field, value in update_data.items():
            setattr(db_sow, field, value)
        
        self.db.commit()
        self.db.refresh(db_sow)
        return self._to_pydantic(db_sow)
    
    def update_status(self, sow_id: int, new_status: SOWStatus, changed_by: str = None, notes: str = None) -> Optional[SOWInDB]:
        """Update SOW status and record history"""
        db_sow = self.db.query(SOWModel).filter(SOWModel.id == sow_id).first()
        if not db_sow:
            return None
        
        old_status = db_sow.status
        db_sow.status = new_status.value
        
        # Create status history entry
        history = StatusHistoryModel(
            sow_id=sow_id,
            from_status=old_status,
            to_status=new_status.value,
            changed_by=changed_by,
            notes=notes
        )
        self.db.add(history)
        self.db.commit()
        self.db.refresh(db_sow)
        
        return self._to_pydantic(db_sow)
    
    def delete(self, sow_id: int) -> bool:
        """Delete a SOW"""
        db_sow = self.db.query(SOWModel).filter(SOWModel.id == sow_id).first()
        if not db_sow:
            return False
        self.db.delete(db_sow)
        self.db.commit()
        return True
    
    def get_expiring_soon(self, days: int = 30) -> List[SOWInDB]:
        """Get SOWs expiring within specified days"""
        today = date.today()
        end_threshold = date(today.year, today.month, today.day)
        
        from datetime import timedelta
        end_threshold = today + timedelta(days=days)
        
        sows = self.db.query(SOWModel).filter(
            and_(
                SOWModel.end_date != None,
                SOWModel.end_date <= end_threshold,
                SOWModel.end_date >= today,
                SOWModel.status != SOWStatus.EXPIRED.value,
                SOWModel.status != SOWStatus.CANCELLED.value
            )
        ).order_by(SOWModel.end_date).all()
        
        return [self._to_pydantic(s) for s in sows]
    
    def get_status_counts(self) -> Dict[str, int]:
        """Get count of SOWs by status"""
        results = self.db.query(
            SOWModel.status, 
            func.count(SOWModel.id)
        ).group_by(SOWModel.status).all()
        
        return {status: count for status, count in results}
    
    def get_next_sow_number(self, client_name: str) -> str:
        """Get next sequential SOW number for a client"""
        last_sow = self.db.query(SOWModel).filter(
            SOWModel.client_name == client_name
        ).order_by(desc(SOWModel.sow_number)).first()
        
        if last_sow:
            try:
                last_num = int(last_sow.sow_number)
                return str(last_num + 1).zfill(3)
            except ValueError:
                pass
        
        return "001"
    
    def _to_pydantic(self, db_sow: SOWModel) -> SOWInDB:
        """Convert DB model to Pydantic model"""
        # Convert profiles from JSON to SOWProfile objects
        profiles = [SOWProfile(**p) for p in (db_sow.profiles or [])]
        
        return SOWInDB(
            id=db_sow.id,
            sow_number=db_sow.sow_number,
            client_id=db_sow.client_id,
            client_name=db_sow.client_name,
            provider_name=db_sow.provider_name,
            effective_date=db_sow.effective_date,
            end_date=db_sow.end_date,
            minimum_engagement_months=db_sow.minimum_engagement_months,
            status=SOWStatus(db_sow.status),
            profiles=profiles,
            scope=db_sow.scope or [],
            document_path=db_sow.document_path,
            version=db_sow.version,
            previous_version_id=db_sow.previous_version_id,
            created_at=db_sow.created_at,
            updated_at=db_sow.updated_at
        )


class StatusHistoryRepository:
    """Repository for Status History operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, history: StatusHistoryCreate) -> StatusHistoryInDB:
        """Create a status history entry"""
        db_history = StatusHistoryModel(
            sow_id=history.sow_id,
            from_status=history.from_status.value if history.from_status else None,
            to_status=history.to_status.value,
            changed_by=history.changed_by,
            notes=history.notes
        )
        self.db.add(db_history)
        self.db.commit()
        self.db.refresh(db_history)
        return self._to_pydantic(db_history)
    
    def get_by_sow(self, sow_id: int) -> List[StatusHistoryInDB]:
        """Get all status history for a SOW"""
        history = self.db.query(StatusHistoryModel).filter(
            StatusHistoryModel.sow_id == sow_id
        ).order_by(desc(StatusHistoryModel.changed_at)).all()
        return [self._to_pydantic(h) for h in history]
    
    def get_latest(self, sow_id: int) -> Optional[StatusHistoryInDB]:
        """Get most recent status change for a SOW"""
        history = self.db.query(StatusHistoryModel).filter(
            StatusHistoryModel.sow_id == sow_id
        ).order_by(desc(StatusHistoryModel.changed_at)).first()
        return self._to_pydantic(history) if history else None
    
    def _to_pydantic(self, db_history: StatusHistoryModel) -> StatusHistoryInDB:
        """Convert DB model to Pydantic model"""
        return StatusHistoryInDB(
            id=db_history.id,
            sow_id=db_history.sow_id,
            from_status=StatusType(db_history.from_status) if db_history.from_status else None,
            to_status=StatusType(db_history.to_status),
            changed_by=db_history.changed_by,
            notes=db_history.notes,
            changed_at=db_history.changed_at
        )
