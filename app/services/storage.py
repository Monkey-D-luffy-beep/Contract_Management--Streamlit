"""
Document Storage Service

Handles storage and retrieval of SOW documents organized by client.
"""

import os
import shutil
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import aiofiles
from loguru import logger

from app.config import get_settings


class StorageService:
    """Service for managing document storage"""
    
    def __init__(self):
        self.settings = get_settings()
        self.base_path = Path(self.settings.storage_path)
        self.logger = logger.bind(service="Storage")
        
        # Ensure base directories exist
        self._ensure_directories()
    
    def _ensure_directories(self):
        """Create required directory structure"""
        self.base_path.mkdir(parents=True, exist_ok=True)
        (self.base_path / "clients").mkdir(exist_ok=True)
        (self.base_path / "temp").mkdir(exist_ok=True)
    
    def get_client_path(self, client_name: str) -> Path:
        """Get storage path for a client"""
        # Sanitize client name for filesystem
        safe_name = self._sanitize_name(client_name)
        client_path = self.base_path / "clients" / safe_name
        client_path.mkdir(parents=True, exist_ok=True)
        return client_path
    
    def _sanitize_name(self, name: str) -> str:
        """Sanitize name for use in filesystem"""
        # Remove/replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        safe_name = name
        for char in invalid_chars:
            safe_name = safe_name.replace(char, '_')
        return safe_name.strip()
    
    async def save_document(
        self,
        client_name: str,
        sow_number: str,
        content: bytes,
        filename: str
    ) -> str:
        """
        Save a document to client storage
        
        Args:
            client_name: Name of the client
            sow_number: SOW number for organization
            content: File content as bytes
            filename: Original filename
            
        Returns:
            Path to saved file
        """
        client_path = self.get_client_path(client_name)
        
        # Create SOW-specific folder
        sow_folder = client_path / f"SOW_{sow_number}"
        sow_folder.mkdir(exist_ok=True)
        
        # Generate unique filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = self._sanitize_name(filename)
        final_filename = f"{timestamp}_{safe_filename}"
        
        file_path = sow_folder / final_filename
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        
        self.logger.info(f"Saved document: {file_path}")
        return str(file_path)
    
    async def save_document_sync(
        self,
        client_name: str,
        sow_number: str,
        content: bytes,
        filename: str
    ) -> str:
        """Synchronous version of save_document"""
        client_path = self.get_client_path(client_name)
        
        sow_folder = client_path / f"SOW_{sow_number}"
        sow_folder.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = self._sanitize_name(filename)
        final_filename = f"{timestamp}_{safe_filename}"
        
        file_path = sow_folder / final_filename
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        self.logger.info(f"Saved document: {file_path}")
        return str(file_path)
    
    def list_client_documents(self, client_name: str) -> List[dict]:
        """List all documents for a client"""
        client_path = self.get_client_path(client_name)
        documents = []
        
        if not client_path.exists():
            return documents
        
        for sow_folder in client_path.iterdir():
            if sow_folder.is_dir() and sow_folder.name.startswith("SOW_"):
                sow_number = sow_folder.name.replace("SOW_", "")
                
                for file in sow_folder.iterdir():
                    if file.is_file():
                        documents.append({
                            "sow_number": sow_number,
                            "filename": file.name,
                            "path": str(file),
                            "size": file.stat().st_size,
                            "modified": datetime.fromtimestamp(file.stat().st_mtime).isoformat()
                        })
        
        return documents
    
    def list_all_clients(self) -> List[str]:
        """List all clients with stored documents"""
        clients_path = self.base_path / "clients"
        
        if not clients_path.exists():
            return []
        
        return [d.name for d in clients_path.iterdir() if d.is_dir()]
    
    async def read_document(self, file_path: str) -> Optional[bytes]:
        """Read document content"""
        path = Path(file_path)
        
        if not path.exists():
            self.logger.error(f"Document not found: {file_path}")
            return None
        
        async with aiofiles.open(path, 'rb') as f:
            return await f.read()
    
    def delete_document(self, file_path: str) -> bool:
        """Delete a document"""
        path = Path(file_path)
        
        if not path.exists():
            return False
        
        try:
            path.unlink()
            self.logger.info(f"Deleted document: {file_path}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete {file_path}: {e}")
            return False
    
    def copy_to_client(self, source_path: str, client_name: str, sow_number: str) -> Optional[str]:
        """Copy an existing file to client storage"""
        source = Path(source_path)
        
        if not source.exists():
            self.logger.error(f"Source file not found: {source_path}")
            return None
        
        client_path = self.get_client_path(client_name)
        sow_folder = client_path / f"SOW_{sow_number}"
        sow_folder.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_filename = f"{timestamp}_{source.name}"
        dest_path = sow_folder / dest_filename
        
        shutil.copy2(source, dest_path)
        self.logger.info(f"Copied {source_path} to {dest_path}")
        
        return str(dest_path)
    
    def get_storage_stats(self) -> dict:
        """Get storage statistics"""
        total_size = 0
        total_files = 0
        clients = self.list_all_clients()
        
        for client in clients:
            docs = self.list_client_documents(client)
            total_files += len(docs)
            total_size += sum(d['size'] for d in docs)
        
        return {
            "total_clients": len(clients),
            "total_documents": total_files,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "storage_path": str(self.base_path)
        }
