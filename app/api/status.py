"""
Status API Endpoints

REST API for status tracking and workflow management.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.db.database import get_db
from app.db.repositories import SOWRepository, StatusHistoryRepository
from app.models.status import (
    StatusType, 
    StatusHistoryCreate, 
    StatusHistoryInDB,
    StatusHistoryResponse,
    StatusTransition,
    STATUS_TRANSITIONS,
    WorkflowState
)
from app.models.sow import SOWStatus

router = APIRouter(prefix="/status", tags=["Status"])


@router.get("/workflow")
def get_workflow_definition():
    """Get the complete workflow definition with valid transitions"""
    workflow = {}
    for status, transitions in STATUS_TRANSITIONS.items():
        workflow[status.value] = {
            "can_transition_to": [t.value for t in transitions],
            "is_terminal": len(transitions) == 0
        }
    
    return {
        "workflow": workflow,
        "statuses": [s.value for s in StatusType],
        "terminal_statuses": ["Completed", "Expired", "Cancelled"]
    }


@router.post("/validate-transition")
def validate_status_transition(
    from_status: StatusType,
    to_status: StatusType
):
    """Check if a status transition is valid"""
    transition = StatusTransition.validate_transition(from_status, to_status)
    
    if not transition.is_valid:
        valid_next = STATUS_TRANSITIONS.get(from_status, [])
        return {
            "valid": False,
            "message": f"Cannot transition from '{from_status.value}' to '{to_status.value}'",
            "valid_transitions": [s.value for s in valid_next]
        }
    
    return {
        "valid": True,
        "message": f"Transition from '{from_status.value}' to '{to_status.value}' is valid"
    }


@router.get("/history/{sow_id}", response_model=List[StatusHistoryResponse])
def get_sow_status_history(sow_id: int, db: Session = Depends(get_db)):
    """Get complete status history for a SOW"""
    sow_repo = SOWRepository(db)
    sow = sow_repo.get_by_id(sow_id)
    
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    
    history_repo = StatusHistoryRepository(db)
    history = history_repo.get_by_sow(sow_id)
    
    # Calculate duration in each status
    response = []
    for i, entry in enumerate(history):
        duration = None
        if i < len(history) - 1:
            next_entry = history[i + 1]
            delta = entry.changed_at - next_entry.changed_at
            duration = _format_duration(delta.total_seconds())
        
        response.append(StatusHistoryResponse(
            **entry.model_dump(),
            duration_in_status=duration
        ))
    
    return response


@router.get("/sow/{sow_id}/state", response_model=WorkflowState)
def get_sow_workflow_state(sow_id: int, db: Session = Depends(get_db)):
    """Get current workflow state for a SOW"""
    sow_repo = SOWRepository(db)
    history_repo = StatusHistoryRepository(db)
    
    sow = sow_repo.get_by_id(sow_id)
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    
    # Get history
    history = history_repo.get_by_sow(sow_id)
    
    # Calculate days in current status
    latest = history[0] if history else None
    days_in_status = 0
    if latest:
        delta = datetime.utcnow() - latest.changed_at
        days_in_status = delta.days
    
    # Get valid next statuses
    current_status = StatusType(sow.status.value)
    next_statuses = STATUS_TRANSITIONS.get(current_status, [])
    
    return WorkflowState(
        sow_id=sow.id,
        sow_number=sow.sow_number,
        client_name=sow.client_name,
        current_status=current_status,
        last_updated=sow.updated_at,
        days_in_current_status=days_in_status,
        next_valid_statuses=next_statuses,
        history=[StatusHistoryResponse(**h.model_dump()) for h in history[:10]]  # Last 10
    )


@router.post("/sow/{sow_id}/transition")
def transition_sow_status(
    sow_id: int,
    to_status: StatusType,
    changed_by: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Transition a SOW to a new status"""
    sow_repo = SOWRepository(db)
    
    sow = sow_repo.get_by_id(sow_id)
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    
    # Validate transition
    current_status = StatusType(sow.status.value)
    transition = StatusTransition.validate_transition(current_status, to_status)
    
    if not transition.is_valid:
        valid_next = STATUS_TRANSITIONS.get(current_status, [])
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"Invalid transition from '{current_status.value}' to '{to_status.value}'",
                "valid_transitions": [s.value for s in valid_next]
            }
        )
    
    # Perform transition
    updated = sow_repo.update_status(
        sow_id, 
        SOWStatus(to_status.value), 
        changed_by, 
        notes
    )
    
    return {
        "message": f"SOW status updated to '{to_status.value}'",
        "sow": updated.model_dump(),
        "transition": {
            "from": current_status.value,
            "to": to_status.value
        }
    }


@router.get("/dashboard")
def get_status_dashboard(db: Session = Depends(get_db)):
    """Get dashboard data with status overview"""
    sow_repo = SOWRepository(db)
    
    # Get counts by status
    status_counts = sow_repo.get_status_counts()
    total = sum(status_counts.values())
    
    # Get expiring SOWs
    expiring_30 = sow_repo.get_expiring_soon(30)
    expiring_7 = [s for s in expiring_30 if s.end_date and (s.end_date - datetime.now().date()).days <= 7]
    
    # Get recent SOWs
    recent = sow_repo.get_all(limit=5)
    
    # Status breakdown
    status_breakdown = []
    for status in StatusType:
        count = status_counts.get(status.value, 0)
        status_breakdown.append({
            "status": status.value,
            "count": count,
            "percentage": round((count / total) * 100, 1) if total > 0 else 0
        })
    
    return {
        "total_sows": total,
        "status_breakdown": status_breakdown,
        "expiring_within_30_days": len(expiring_30),
        "expiring_within_7_days": len(expiring_7),
        "expiring_sows": [
            {
                "id": s.id,
                "sow_number": s.sow_number,
                "client_name": s.client_name,
                "end_date": s.end_date.isoformat() if s.end_date else None,
                "days_until_expiry": (s.end_date - datetime.now().date()).days if s.end_date else None
            }
            for s in expiring_30[:10]
        ],
        "recent_sows": [
            {
                "id": s.id,
                "sow_number": s.sow_number,
                "client_name": s.client_name,
                "status": s.status.value,
                "updated_at": s.updated_at.isoformat()
            }
            for s in recent
        ]
    }


def _format_duration(seconds: float) -> str:
    """Format duration in seconds to human readable string"""
    if seconds < 60:
        return f"{int(seconds)} seconds"
    elif seconds < 3600:
        return f"{int(seconds / 60)} minutes"
    elif seconds < 86400:
        return f"{int(seconds / 3600)} hours"
    else:
        days = int(seconds / 86400)
        return f"{days} day{'s' if days != 1 else ''}"
