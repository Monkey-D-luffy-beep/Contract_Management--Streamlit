"""
Application Configuration
"""

from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # App Info
    app_name: str = "Contract_Management_POC"
    app_version: str = "1.0.0"
    debug: bool = True
    
    # Database
    database_url: str = "sqlite:///./data/contracts.db"
    
    # Storage
    storage_path: str = "./storage/documents"
    
    # Reminders (days before expiry)
    reminder_days_before_expiry: str = "30,14,7"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    @property
    def reminder_days(self) -> List[int]:
        """Parse reminder days string into list of integers"""
        return [int(d.strip()) for d in self.reminder_days_before_expiry.split(",")]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Create directories if they don't exist
def init_directories():
    """Initialize required directories"""
    settings = get_settings()
    
    # Create storage directory
    os.makedirs(settings.storage_path, exist_ok=True)
    
    # Create data directory for SQLite
    os.makedirs("./data", exist_ok=True)
    
    # Create storage subdirectories
    os.makedirs(f"{settings.storage_path}/clients", exist_ok=True)
