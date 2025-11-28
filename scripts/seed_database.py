"""
Seed Database with Sample Data

Run this script to populate the database with sample SOWs for testing.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import init_directories
from app.db.database import init_db, SessionLocal
from app.db.repositories import SOWRepository, ClientRepository, StatusHistoryRepository
from app.services.parser import SOWParser
from app.models.sow import SOWCreate, SOWProfile, SOWStatus
from app.models.client import ClientCreate
from app.models.status import StatusHistoryCreate, StatusType
from pathlib import Path


def seed_database():
    """Seed the database with sample data"""
    print("🌱 Seeding database...")
    
    # Initialize
    init_directories()
    init_db()
    
    db = SessionLocal()
    
    try:
        client_repo = ClientRepository(db)
        sow_repo = SOWRepository(db)
        history_repo = StatusHistoryRepository(db)
        
        # Create sample clients
        print("Creating clients...")
        
        clients_data = [
            ClientCreate(
                name="XYZ Corp",
                contact_name="John Smith",
                contact_email="john.smith@xyzcorp.com",
                industry="Technology",
                notes="Long-term client since 2023"
            ),
            ClientCreate(
                name="ABC Technologies Inc.",
                contact_name="Jane Doe",
                contact_email="jane.doe@abctech.com",
                industry="Software",
                notes="New client - high potential"
            ),
            ClientCreate(
                name="Global Solutions Ltd",
                contact_name="Mike Johnson",
                contact_email="mike@globalsolutions.com",
                industry="Consulting",
                notes="Enterprise client"
            )
        ]
        
        created_clients = []
        for client_data in clients_data:
            existing = client_repo.get_by_name(client_data.name)
            if not existing:
                client = client_repo.create(client_data)
                created_clients.append(client)
                print(f"  ✅ Created client: {client.name}")
            else:
                created_clients.append(existing)
                print(f"  ⏭️ Client already exists: {existing.name}")
        
        # Parse and import sample SOWs from files
        print("\nImporting sample SOWs...")
        
        samples_dir = Path(__file__).parent.parent / "samples"
        parser = SOWParser()
        
        for sow_file in samples_dir.glob("*.md"):
            print(f"  📄 Parsing {sow_file.name}...")
            
            sow_data = parser.parse_file(str(sow_file))
            if sow_data:
                # Check if already exists
                existing = sow_repo.get_by_number(sow_data.sow_number)
                if existing:
                    print(f"    ⏭️ SOW {sow_data.sow_number} already exists")
                    continue
                
                # Find or create client
                client = client_repo.get_or_create(sow_data.client_name)
                sow_data.client_id = client.id
                sow_data.document_path = str(sow_file)
                
                # Create SOW
                sow = sow_repo.create(sow_data)
                print(f"    ✅ Created SOW: {sow.sow_number} - {sow.client_name}")
                
                # Add initial status history
                history_repo.create(StatusHistoryCreate(
                    sow_id=sow.id,
                    from_status=None,
                    to_status=StatusType.DRAFT,
                    changed_by="System",
                    notes="Initial creation"
                ))
        
        # Create additional sample SOWs programmatically
        print("\nCreating additional sample SOWs...")
        
        from datetime import date
        from dateutil.relativedelta import relativedelta
        
        additional_sows = [
            SOWCreate(
                sow_number="001",
                client_name="Global Solutions Ltd",
                provider_name="BairesDev LLC",
                effective_date=date(2025, 6, 1),
                end_date=date(2025, 12, 1),
                minimum_engagement_months=6,
                status=SOWStatus.COMPLETED,
                profiles=[
                    SOWProfile(title="Backend Developer", hourly_rate=70.00),
                    SOWProfile(title="Frontend Developer", hourly_rate=65.00)
                ],
                scope=[
                    "API Development",
                    "Database Design",
                    "UI Implementation"
                ]
            ),
            SOWCreate(
                sow_number="002",
                client_name="Global Solutions Ltd",
                provider_name="BairesDev LLC",
                effective_date=date(2025, 12, 1),
                end_date=date(2026, 6, 1),
                minimum_engagement_months=6,
                status=SOWStatus.SENT_FOR_SIGNATURE,
                profiles=[
                    SOWProfile(title="Backend Developer", hourly_rate=75.00),  # Rate increased!
                    SOWProfile(title="Frontend Developer", hourly_rate=68.00),
                    SOWProfile(title="DevOps Engineer", hourly_rate=80.00)  # New role!
                ],
                scope=[
                    "API Development",
                    "Database Design", 
                    "UI Implementation",
                    "Cloud Infrastructure Setup"  # New scope item!
                ]
            ),
            SOWCreate(
                sow_number="005",
                client_name="XYZ Corp",
                provider_name="BairesDev LLC",
                effective_date=date.today() + relativedelta(days=-60),
                end_date=date.today() + relativedelta(days=10),  # Expiring soon!
                minimum_engagement_months=3,
                status=SOWStatus.SIGNED_BY_CLIENT,
                profiles=[
                    SOWProfile(title="Data Analyst", hourly_rate=55.00)
                ],
                scope=["Data Analysis", "Report Generation"]
            )
        ]
        
        for sow_data in additional_sows:
            existing = sow_repo.get_by_number(sow_data.sow_number)
            if existing and existing.client_name == sow_data.client_name:
                print(f"  ⏭️ SOW {sow_data.sow_number} for {sow_data.client_name} already exists")
                continue
            
            client = client_repo.get_or_create(sow_data.client_name)
            sow_data.client_id = client.id
            
            sow = sow_repo.create(sow_data)
            print(f"  ✅ Created SOW: {sow.sow_number} - {sow.client_name} ({sow.status.value})")
            
            # Add status history
            history_repo.create(StatusHistoryCreate(
                sow_id=sow.id,
                from_status=None,
                to_status=StatusType(sow.status.value),
                changed_by="System",
                notes="Seed data"
            ))
        
        print("\n✅ Database seeding completed!")
        print("\nSummary:")
        print(f"  - Clients: {len(client_repo.get_all())}")
        print(f"  - SOWs: {len(sow_repo.get_all())}")
        
        # Show status breakdown
        print("\n  Status breakdown:")
        for status, count in sow_repo.get_status_counts().items():
            print(f"    • {status}: {count}")
        
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
