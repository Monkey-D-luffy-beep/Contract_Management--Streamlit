"""
Database Configuration and Connection

SQLite database setup with SQLAlchemy for the Contract Management POC.
"""

import os
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Date, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

from app.config import get_settings

settings = get_settings()

# Create data directory if it doesn't exist
os.makedirs("./data", exist_ok=True)

# Database URL
DATABASE_URL = settings.database_url

# Create engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # Needed for SQLite
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


# ============================================
# SQLAlchemy ORM Models
# ============================================

class ClientModel(Base):
    """Client table"""
    __tablename__ = "clients"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    contact_name = Column(String(255), nullable=True)
    contact_email = Column(String(255), nullable=True)
    industry = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    sows = relationship("SOWModel", back_populates="client")


class SOWModel(Base):
    """Statement of Work table"""
    __tablename__ = "sows"
    
    id = Column(Integer, primary_key=True, index=True)
    sow_number = Column(String(20), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    client_name = Column(String(255), nullable=False, index=True)
    provider_name = Column(String(255), default="BairesDev LLC")
    
    effective_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    minimum_engagement_months = Column(Integer, default=6)
    
    status = Column(String(50), default="Draft", index=True)
    
    # Store profiles as JSON
    profiles = Column(JSON, default=list)
    
    # Store scope as JSON
    scope = Column(JSON, default=list)
    
    # Document reference
    document_path = Column(String(500), nullable=True)
    
    # Version tracking
    version = Column(String(20), default="1.0")
    previous_version_id = Column(Integer, ForeignKey("sows.id"), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("ClientModel", back_populates="sows")
    status_history = relationship("StatusHistoryModel", back_populates="sow")
    previous_version = relationship("SOWModel", remote_side=[id])


class StatusHistoryModel(Base):
    """Status change history table"""
    __tablename__ = "status_history"
    
    id = Column(Integer, primary_key=True, index=True)
    sow_id = Column(Integer, ForeignKey("sows.id"), nullable=False, index=True)
    from_status = Column(String(50), nullable=True)
    to_status = Column(String(50), nullable=False)
    changed_by = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    changed_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    sow = relationship("SOWModel", back_populates="status_history")


class ReminderModel(Base):
    """Renewal reminders table"""
    __tablename__ = "reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    sow_id = Column(Integer, ForeignKey("sows.id"), nullable=False)
    reminder_date = Column(Date, nullable=False)
    days_before_expiry = Column(Integer, nullable=False)
    sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ============================================
# Database utilities
# ============================================

def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)


def drop_db():
    """Drop all tables (use with caution!)"""
    Base.metadata.drop_all(bind=engine)
