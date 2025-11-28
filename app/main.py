"""
Contract Management POC - FastAPI Application

Main entry point for the REST API.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from app.config import get_settings, init_directories
from app.db.database import init_db
from app.api.sow import router as sow_router
from app.api.clients import router as clients_router
from app.api.status import router as status_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Contract Management POC API...")
    init_directories()
    init_db()
    logger.info("Database initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Contract Management POC API...")


# Create FastAPI app
settings = get_settings()

app = FastAPI(
    title="Contract Management POC",
    description="""
    ## Contract Management POC API
    
    A proof-of-concept application for managing Statement of Work (SOW) documents.
    
    ### Features:
    - **SOW Management**: Create, read, update, delete SOWs
    - **Version Comparison**: Compare changes between SOW versions
    - **Status Tracking**: Track SOW through approval workflow
    - **Client Management**: Manage client information
    - **Document Parsing**: Parse SOW documents from markdown files
    - **Renewal Alerts**: Get alerts for expiring SOWs
    
    ### Workflow States:
    `Draft → Started → Reviewed → Approved → Sent for Signature → Signed by Client → Signed by BairesDev → Completed`
    """,
    version=settings.app_version,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(sow_router)
app.include_router(clients_router)
app.include_router(status_router)


@app.get("/", tags=["Health"])
def root():
    """Root endpoint - API health check"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "database": "connected",
        "version": settings.app_version
    }


@app.get("/storage/stats", tags=["Storage"])
def get_storage_stats():
    """Get storage statistics"""
    from app.services.storage import StorageService
    storage = StorageService()
    return storage.get_storage_stats()


# For running directly with Python
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
