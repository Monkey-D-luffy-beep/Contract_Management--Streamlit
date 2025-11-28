"""
SOW Document Parser

Extracts metadata from Statement of Work markdown documents.
Supports both JSON metadata blocks and markdown table parsing.
"""

import json
import re
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, date
from dateutil import parser as date_parser
from loguru import logger

from app.models.sow import SOWCreate, SOWProfile, SOWStatus


class SOWParser:
    """Parser for Statement of Work documents"""
    
    # Regex patterns for extraction
    PATTERNS = {
        'json_metadata': r'```json\s*(.*?)\s*```',
        'sow_number': r'(?:SOW|Statement of Work)\s*(?:#|Number)?\s*(\d{3})',
        'client_name': r'\*\*Client\*\*\s*\|\s*([^\|]+)',
        'effective_date': r'(?:Effective Date|effective as of)\s*(?:\*\*)?([A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})',
        'engagement_months': r'(?:minimum engagement term of)\s*\*\*([a-z]+)\s*\((\d+)\)\s*months\*\*',
        'hourly_rate': r'\|\s*([^|]+?)\s*\|\s*\$(\d+(?:\.\d{2})?)\s*\|',
    }
    
    def __init__(self):
        self.logger = logger.bind(service="SOWParser")
    
    def parse_file(self, file_path: str) -> Optional[SOWCreate]:
        """
        Parse a SOW document file and extract metadata
        
        Args:
            file_path: Path to the markdown file
            
        Returns:
            SOWCreate object with extracted data, or None if parsing fails
        """
        path = Path(file_path)
        
        if not path.exists():
            self.logger.error(f"File not found: {file_path}")
            return None
        
        try:
            content = path.read_text(encoding='utf-8')
            return self.parse_content(content, file_path)
        except Exception as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            return None
    
    def parse_content(self, content: str, source_path: Optional[str] = None) -> Optional[SOWCreate]:
        """
        Parse SOW content and extract metadata
        
        Args:
            content: Raw markdown content
            source_path: Optional source file path
            
        Returns:
            SOWCreate object with extracted data
        """
        # First, try to extract JSON metadata block (preferred)
        json_data = self._extract_json_metadata(content)
        
        if json_data:
            self.logger.info("Found JSON metadata block, using structured data")
            return self._create_sow_from_json(json_data, source_path)
        
        # Fall back to regex parsing
        self.logger.info("No JSON metadata found, using regex parsing")
        return self._parse_markdown(content, source_path)
    
    def _extract_json_metadata(self, content: str) -> Optional[Dict[str, Any]]:
        """Extract JSON metadata block from document"""
        match = re.search(self.PATTERNS['json_metadata'], content, re.DOTALL)
        
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError as e:
                self.logger.warning(f"Failed to parse JSON metadata: {e}")
        
        return None
    
    def _create_sow_from_json(self, data: Dict[str, Any], source_path: Optional[str]) -> SOWCreate:
        """Create SOWCreate from JSON metadata"""
        
        # Parse profiles
        profiles = []
        for profile_data in data.get('profiles', []):
            profiles.append(SOWProfile(
                title=profile_data.get('title', 'Unknown'),
                hourly_rate=float(profile_data.get('hourly_rate', 0))
            ))
        
        # Parse dates
        effective_date = self._parse_date(data.get('effective_date'))
        end_date = self._parse_date(data.get('end_date'))
        
        # Parse status
        status_str = data.get('status', 'Draft')
        try:
            status = SOWStatus(status_str)
        except ValueError:
            status = SOWStatus.DRAFT
        
        return SOWCreate(
            sow_number=str(data.get('sow_number', '000')),
            client_name=data.get('client_name', 'Unknown Client'),
            provider_name=data.get('provider_name', 'BairesDev LLC'),
            effective_date=effective_date or date.today(),
            end_date=end_date,
            minimum_engagement_months=int(data.get('minimum_engagement_months', 6)),
            status=status,
            profiles=profiles,
            scope=data.get('scope', []),
            document_path=source_path
        )
    
    def _parse_markdown(self, content: str, source_path: Optional[str]) -> Optional[SOWCreate]:
        """Parse SOW using regex patterns on markdown content"""
        
        # Extract SOW number
        sow_match = re.search(self.PATTERNS['sow_number'], content, re.IGNORECASE)
        sow_number = sow_match.group(1) if sow_match else "000"
        
        # Extract client name from table or text
        client_match = re.search(self.PATTERNS['client_name'], content)
        if client_match:
            client_name = client_match.group(1).strip()
        else:
            # Try to find in the agreement text
            client_text_match = re.search(r'between\s+\*\*([^*]+)\*\*\s*\("Client"\)', content)
            client_name = client_text_match.group(1).strip() if client_text_match else "Unknown Client"
        
        # Extract effective date
        date_match = re.search(self.PATTERNS['effective_date'], content, re.IGNORECASE)
        effective_date = None
        if date_match:
            effective_date = self._parse_date(date_match.group(1))
        effective_date = effective_date or date.today()
        
        # Extract engagement term
        engagement_match = re.search(self.PATTERNS['engagement_months'], content, re.IGNORECASE)
        if engagement_match:
            engagement_months = int(engagement_match.group(2))
        else:
            engagement_months = 6  # Default
        
        # Calculate end date
        end_date = self._calculate_end_date(effective_date, engagement_months)
        
        # Extract profiles/rates
        profiles = self._extract_profiles(content)
        
        # Extract scope
        scope = self._extract_scope(content)
        
        return SOWCreate(
            sow_number=sow_number,
            client_name=client_name,
            provider_name="BairesDev LLC",
            effective_date=effective_date,
            end_date=end_date,
            minimum_engagement_months=engagement_months,
            status=SOWStatus.DRAFT,
            profiles=profiles,
            scope=scope,
            document_path=source_path
        )
    
    def _extract_profiles(self, content: str) -> List[SOWProfile]:
        """Extract rate card profiles from content"""
        profiles = []
        
        # Find all rate matches in table format
        rate_matches = re.findall(self.PATTERNS['hourly_rate'], content)
        
        for title, rate in rate_matches:
            title = title.strip()
            # Skip header rows
            if title.lower() in ['profile', 'role', 'position', 'hourly rate']:
                continue
            
            profiles.append(SOWProfile(
                title=title,
                hourly_rate=float(rate)
            ))
        
        return profiles
    
    def _extract_scope(self, content: str) -> List[str]:
        """Extract scope items from content"""
        scope = []
        
        # Look for scope section
        scope_section = re.search(
            r'##?\s*Scope.*?\n(.*?)(?=\n##|\n---|\Z)',
            content,
            re.DOTALL | re.IGNORECASE
        )
        
        if scope_section:
            scope_text = scope_section.group(1)
            # Extract bullet points
            bullets = re.findall(r'^[-*]\s*(.+)$', scope_text, re.MULTILINE)
            scope = [b.strip() for b in bullets if b.strip()]
        
        return scope
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[date]:
        """Parse various date formats into date object"""
        if not date_str:
            return None
        
        try:
            # Handle ISO format (2025-11-21)
            if re.match(r'^\d{4}-\d{2}-\d{2}$', str(date_str)):
                return datetime.strptime(str(date_str), '%Y-%m-%d').date()
            
            # Use dateutil for flexible parsing
            parsed = date_parser.parse(str(date_str))
            return parsed.date()
        except Exception as e:
            self.logger.warning(f"Failed to parse date '{date_str}': {e}")
            return None
    
    def _calculate_end_date(self, start_date: date, months: int) -> date:
        """Calculate end date by adding months to start date"""
        from dateutil.relativedelta import relativedelta
        return start_date + relativedelta(months=months)
    
    def validate_sow(self, sow: SOWCreate) -> Dict[str, Any]:
        """
        Validate a parsed SOW and return validation results
        
        Returns:
            Dict with 'valid' boolean and 'errors' list
        """
        errors = []
        warnings = []
        
        # Check required fields
        if not sow.sow_number or sow.sow_number == "000":
            errors.append("SOW number is missing or invalid")
        
        if not sow.client_name or sow.client_name == "Unknown Client":
            errors.append("Client name is missing")
        
        if not sow.profiles:
            warnings.append("No rate profiles found in document")
        
        if not sow.scope:
            warnings.append("No scope items found in document")
        
        # Validate dates
        if sow.end_date and sow.effective_date >= sow.end_date:
            errors.append("End date must be after effective date")
        
        # Validate rates
        for profile in sow.profiles:
            if profile.hourly_rate <= 0:
                errors.append(f"Invalid hourly rate for {profile.title}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }


# Convenience function
def parse_sow_file(file_path: str) -> Optional[SOWCreate]:
    """Quick function to parse a SOW file"""
    parser = SOWParser()
    return parser.parse_file(file_path)
