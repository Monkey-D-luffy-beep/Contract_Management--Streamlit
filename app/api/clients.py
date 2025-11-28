"""
Client API Endpoints

REST API for Client CRUD operations.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.database import get_db
from app.db.repositories import ClientRepository, SOWRepository
from app.models.client import ClientCreate, ClientUpdate, ClientInDB, ClientResponse

router = APIRouter(prefix="/clients", tags=["Clients"])


@router.post("/", response_model=ClientInDB, status_code=201)
def create_client(client: ClientCreate, db: Session = Depends(get_db)):
    """Create a new client"""
    repo = ClientRepository(db)
    
    # Check if client already exists
    existing = repo.get_by_name(client.name)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Client with name '{client.name}' already exists"
        )
    
    return repo.create(client)


@router.get("/", response_model=List[ClientResponse])
def list_clients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    active_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    """List all clients"""
    repo = ClientRepository(db)
    sow_repo = SOWRepository(db)
    
    clients = repo.get_all(skip=skip, limit=limit, active_only=active_only)
    
    # Enrich with SOW counts
    response = []
    for client in clients:
        sows = sow_repo.get_by_client(client.name)
        active_count = len([s for s in sows if s.status.value not in ['Completed', 'Expired', 'Cancelled']])
        
        response.append(ClientResponse(
            **client.model_dump(),
            active_sow_count=active_count,
            total_sow_count=len(sows)
        ))
    
    return response


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(client_id: int, db: Session = Depends(get_db)):
    """Get a specific client by ID"""
    repo = ClientRepository(db)
    sow_repo = SOWRepository(db)
    
    client = repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    sows = sow_repo.get_by_client(client.name)
    active_count = len([s for s in sows if s.status.value not in ['Completed', 'Expired', 'Cancelled']])
    
    return ClientResponse(
        **client.model_dump(),
        active_sow_count=active_count,
        total_sow_count=len(sows)
    )


@router.get("/name/{name}", response_model=ClientResponse)
def get_client_by_name(name: str, db: Session = Depends(get_db)):
    """Get a specific client by name"""
    repo = ClientRepository(db)
    sow_repo = SOWRepository(db)
    
    client = repo.get_by_name(name)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    sows = sow_repo.get_by_client(client.name)
    active_count = len([s for s in sows if s.status.value not in ['Completed', 'Expired', 'Cancelled']])
    
    return ClientResponse(
        **client.model_dump(),
        active_sow_count=active_count,
        total_sow_count=len(sows)
    )


@router.put("/{client_id}", response_model=ClientInDB)
def update_client(client_id: int, client: ClientUpdate, db: Session = Depends(get_db)):
    """Update a client"""
    repo = ClientRepository(db)
    updated = repo.update(client_id, client)
    if not updated:
        raise HTTPException(status_code=404, detail="Client not found")
    return updated


@router.delete("/{client_id}")
def delete_client(client_id: int, db: Session = Depends(get_db)):
    """Soft delete a client (deactivate)"""
    repo = ClientRepository(db)
    if not repo.delete(client_id):
        raise HTTPException(status_code=404, detail="Client not found")
    return {"message": "Client deactivated successfully"}


@router.get("/{client_id}/sows")
def get_client_sows(client_id: int, db: Session = Depends(get_db)):
    """Get all SOWs for a client"""
    client_repo = ClientRepository(db)
    sow_repo = SOWRepository(db)
    
    client = client_repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    sows = sow_repo.get_by_client(client.name)
    
    return {
        "client": client.model_dump(),
        "sows": [s.model_dump() for s in sows],
        "total": len(sows)
    }


@router.get("/{client_id}/documents")
def get_client_documents(client_id: int, db: Session = Depends(get_db)):
    """Get all stored documents for a client"""
    from app.services.storage import StorageService
    
    client_repo = ClientRepository(db)
    client = client_repo.get_by_id(client_id)
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    storage = StorageService()
    documents = storage.list_client_documents(client.name)
    
    return {
        "client": client.name,
        "documents": documents,
        "total": len(documents)
    }
