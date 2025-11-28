"""
SOW API Endpoints

REST API for Statement of Work CRUD operations and comparison.
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from app.db.database import get_db
from app.db.repositories import SOWRepository, ClientRepository
from app.models.sow import (
    SOWCreate, SOWUpdate, SOWInDB, SOWResponse, 
    SOWStatus, SOWComparison
)
from app.services.parser import SOWParser
from app.services.comparison import SOWComparisonService
from app.services.storage import StorageService

router = APIRouter(prefix="/sows", tags=["SOWs"])


@router.post("/", response_model=SOWInDB, status_code=201)
def create_sow(sow: SOWCreate, db: Session = Depends(get_db)):
    """Create a new Statement of Work"""
    repo = SOWRepository(db)
    
    # Ensure client exists
    client_repo = ClientRepository(db)
    client = client_repo.get_or_create(sow.client_name)
    sow.client_id = client.id
    
    return repo.create(sow)


@router.get("/", response_model=List[SOWResponse])
def list_sows(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    status: Optional[str] = None,
    client_name: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all SOWs with optional filters"""
    repo = SOWRepository(db)
    sows = repo.get_all(skip=skip, limit=limit, status=status, client_name=client_name)
    return [SOWResponse.from_db(sow) for sow in sows]


@router.get("/expiring", response_model=List[SOWResponse])
def get_expiring_sows(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get SOWs expiring within specified days"""
    repo = SOWRepository(db)
    sows = repo.get_expiring_soon(days=days)
    return [SOWResponse.from_db(sow) for sow in sows]


@router.get("/stats")
def get_sow_stats(db: Session = Depends(get_db)):
    """Get SOW statistics by status"""
    repo = SOWRepository(db)
    status_counts = repo.get_status_counts()
    total = sum(status_counts.values())
    
    return {
        "total_sows": total,
        "by_status": status_counts,
        "percentages": {
            status: round((count / total) * 100, 1) if total > 0 else 0
            for status, count in status_counts.items()
        }
    }


@router.get("/{sow_id}", response_model=SOWResponse)
def get_sow(sow_id: int, db: Session = Depends(get_db)):
    """Get a specific SOW by ID"""
    repo = SOWRepository(db)
    sow = repo.get_by_id(sow_id)
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    return SOWResponse.from_db(sow)


@router.get("/number/{sow_number}", response_model=SOWResponse)
def get_sow_by_number(sow_number: str, db: Session = Depends(get_db)):
    """Get a specific SOW by number"""
    repo = SOWRepository(db)
    sow = repo.get_by_number(sow_number)
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    return SOWResponse.from_db(sow)


@router.put("/{sow_id}", response_model=SOWInDB)
def update_sow(sow_id: int, sow: SOWUpdate, db: Session = Depends(get_db)):
    """Update a SOW"""
    repo = SOWRepository(db)
    updated = repo.update(sow_id, sow)
    if not updated:
        raise HTTPException(status_code=404, detail="SOW not found")
    return updated


@router.delete("/{sow_id}")
def delete_sow(sow_id: int, db: Session = Depends(get_db)):
    """Delete a SOW"""
    repo = SOWRepository(db)
    if not repo.delete(sow_id):
        raise HTTPException(status_code=404, detail="SOW not found")
    return {"message": "SOW deleted successfully"}


@router.post("/{sow_id}/status", response_model=SOWInDB)
def update_sow_status(
    sow_id: int,
    new_status: SOWStatus,
    changed_by: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Update the status of a SOW"""
    repo = SOWRepository(db)
    updated = repo.update_status(sow_id, new_status, changed_by, notes)
    if not updated:
        raise HTTPException(status_code=404, detail="SOW not found")
    return updated


@router.post("/compare", response_model=SOWComparison)
def compare_sows(
    sow_a_id: int,
    sow_b_id: int,
    db: Session = Depends(get_db)
):
    """Compare two SOW versions"""
    repo = SOWRepository(db)
    
    sow_a = repo.get_by_id(sow_a_id)
    sow_b = repo.get_by_id(sow_b_id)
    
    if not sow_a or not sow_b:
        raise HTTPException(status_code=404, detail="One or both SOWs not found")
    
    comparison_service = SOWComparisonService()
    return comparison_service.compare(sow_a, sow_b)


@router.post("/parse")
async def parse_sow_file(file: UploadFile = File(...)):
    """Parse an uploaded SOW document"""
    if not file.filename.endswith(('.md', '.markdown', '.txt')):
        raise HTTPException(
            status_code=400, 
            detail="Only markdown files are supported"
        )
    
    content = await file.read()
    parser = SOWParser()
    
    try:
        sow = parser.parse_content(content.decode('utf-8'), file.filename)
        validation = parser.validate_sow(sow)
        
        return {
            "parsed_sow": sow.model_dump(),
            "validation": validation
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse document: {str(e)}")


@router.post("/import")
async def import_sow_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Import and save a SOW document"""
    if not file.filename.endswith(('.md', '.markdown', '.txt')):
        raise HTTPException(
            status_code=400,
            detail="Only markdown files are supported"
        )
    
    content = await file.read()
    parser = SOWParser()
    
    try:
        # Parse the document
        sow = parser.parse_content(content.decode('utf-8'), file.filename)
        
        # Save document to storage
        storage = StorageService()
        doc_path = await storage.save_document(
            sow.client_name,
            sow.sow_number,
            content,
            file.filename
        )
        sow.document_path = doc_path
        
        # Ensure client exists
        client_repo = ClientRepository(db)
        client = client_repo.get_or_create(sow.client_name)
        sow.client_id = client.id
        
        # Save to database
        repo = SOWRepository(db)
        saved_sow = repo.create(sow)
        
        return {
            "message": "SOW imported successfully",
            "sow": saved_sow.model_dump(),
            "document_path": doc_path
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to import document: {str(e)}")


@router.get("/client/{client_name}", response_model=List[SOWResponse])
def get_sows_by_client(client_name: str, db: Session = Depends(get_db)):
    """Get all SOWs for a specific client"""
    repo = SOWRepository(db)
    sows = repo.get_by_client(client_name)
    return [SOWResponse.from_db(sow) for sow in sows]


@router.get("/client/{client_name}/next-number")
def get_next_sow_number(client_name: str, db: Session = Depends(get_db)):
    """Get the next sequential SOW number for a client"""
    repo = SOWRepository(db)
    next_number = repo.get_next_sow_number(client_name)
    return {"client_name": client_name, "next_sow_number": next_number}
