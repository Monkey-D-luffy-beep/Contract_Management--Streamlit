"""
SOW Comparison Service

Compares two versions of a Statement of Work to identify changes.
Distinguishes between material changes and expected renewal changes.
"""

from typing import List, Dict, Any, Optional, Tuple
from deepdiff import DeepDiff
from loguru import logger

from app.models.sow import (
    SOWInDB, 
    SOWComparison, 
    SOWChange,
    SOWProfile,
    MATERIAL_CHANGE_FIELDS,
    EXPECTED_CHANGE_FIELDS
)


class SOWComparisonService:
    """Service for comparing SOW versions and detecting changes"""
    
    def __init__(self):
        self.logger = logger.bind(service="SOWComparison")
    
    def compare(self, sow_a: SOWInDB, sow_b: SOWInDB) -> SOWComparison:
        """
        Compare two SOW versions and identify changes
        
        Args:
            sow_a: Older SOW version
            sow_b: Newer SOW version
            
        Returns:
            SOWComparison with detailed change information
        """
        changes = []
        
        # Fields to compare
        comparison_fields = [
            'sow_number',
            'client_name', 
            'provider_name',
            'effective_date',
            'end_date',
            'minimum_engagement_months',
            'scope'
        ]
        
        # Compare simple fields
        for field in comparison_fields:
            old_val = getattr(sow_a, field)
            new_val = getattr(sow_b, field)
            
            if old_val != new_val:
                is_material = field in MATERIAL_CHANGE_FIELDS
                changes.append(SOWChange(
                    field=field,
                    old_value=self._serialize_value(old_val),
                    new_value=self._serialize_value(new_val),
                    is_material=is_material
                ))
        
        # Compare profiles (rate cards) - requires special handling
        profile_changes = self._compare_profiles(sow_a.profiles, sow_b.profiles)
        changes.extend(profile_changes)
        
        # Determine if there are material changes
        has_material = any(c.is_material for c in changes)
        
        # Generate summary
        summary = self._generate_summary(changes, has_material)
        
        return SOWComparison(
            sow_a_id=sow_a.id,
            sow_b_id=sow_b.id,
            sow_a_number=sow_a.sow_number,
            sow_b_number=sow_b.sow_number,
            changes=changes,
            has_material_changes=has_material,
            summary=summary
        )
    
    def _compare_profiles(
        self, 
        profiles_a: List[SOWProfile], 
        profiles_b: List[SOWProfile]
    ) -> List[SOWChange]:
        """Compare rate card profiles between two SOWs"""
        changes = []
        
        # Create lookup by title
        profiles_a_dict = {p.title: p for p in profiles_a}
        profiles_b_dict = {p.title: p for p in profiles_b}
        
        all_titles = set(profiles_a_dict.keys()) | set(profiles_b_dict.keys())
        
        for title in all_titles:
            old_profile = profiles_a_dict.get(title)
            new_profile = profiles_b_dict.get(title)
            
            if old_profile and new_profile:
                # Profile exists in both - check rate change
                if old_profile.hourly_rate != new_profile.hourly_rate:
                    rate_diff = new_profile.hourly_rate - old_profile.hourly_rate
                    rate_pct = (rate_diff / old_profile.hourly_rate) * 100 if old_profile.hourly_rate else 0
                    
                    changes.append(SOWChange(
                        field=f"profiles.{title}.hourly_rate",
                        old_value=f"${old_profile.hourly_rate:.2f}",
                        new_value=f"${new_profile.hourly_rate:.2f} ({rate_pct:+.1f}%)",
                        is_material=True  # Rate changes are always material
                    ))
            
            elif old_profile and not new_profile:
                # Profile removed
                changes.append(SOWChange(
                    field=f"profiles.{title}",
                    old_value=f"{title} @ ${old_profile.hourly_rate:.2f}/hr",
                    new_value="[REMOVED]",
                    is_material=True
                ))
            
            elif new_profile and not old_profile:
                # Profile added
                changes.append(SOWChange(
                    field=f"profiles.{title}",
                    old_value="[NOT PRESENT]",
                    new_value=f"{title} @ ${new_profile.hourly_rate:.2f}/hr",
                    is_material=True
                ))
        
        return changes
    
    def _serialize_value(self, value: Any) -> Any:
        """Serialize value for comparison display"""
        if hasattr(value, 'isoformat'):
            return value.isoformat()
        if isinstance(value, list):
            return value
        return str(value) if value is not None else None
    
    def _generate_summary(self, changes: List[SOWChange], has_material: bool) -> str:
        """Generate a human-readable summary of changes"""
        if not changes:
            return "No changes detected between versions."
        
        material_changes = [c for c in changes if c.is_material]
        expected_changes = [c for c in changes if not c.is_material]
        
        parts = []
        
        if has_material:
            parts.append(f"⚠️ {len(material_changes)} MATERIAL CHANGE(S) DETECTED:")
            for c in material_changes:
                parts.append(f"  • {c.field}: {c.old_value} → {c.new_value}")
        
        if expected_changes:
            parts.append(f"\n✓ {len(expected_changes)} expected renewal change(s):")
            for c in expected_changes:
                parts.append(f"  • {c.field}: {c.old_value} → {c.new_value}")
        
        return "\n".join(parts)
    
    def get_change_report(self, comparison: SOWComparison) -> Dict[str, Any]:
        """Generate a detailed change report suitable for review"""
        return {
            "comparison_id": f"{comparison.sow_a_number}_vs_{comparison.sow_b_number}",
            "older_version": comparison.sow_a_number,
            "newer_version": comparison.sow_b_number,
            "requires_review": comparison.has_material_changes,
            "total_changes": len(comparison.changes),
            "material_changes": [
                c.model_dump() for c in comparison.changes if c.is_material
            ],
            "expected_changes": [
                c.model_dump() for c in comparison.changes if not c.is_material
            ],
            "summary": comparison.summary
        }
    
    def compare_scope(self, scope_a: List[str], scope_b: List[str]) -> Dict[str, Any]:
        """
        Detailed comparison of scope items
        
        Returns dict with added, removed, and unchanged items
        """
        set_a = set(scope_a)
        set_b = set(scope_b)
        
        return {
            "added": list(set_b - set_a),
            "removed": list(set_a - set_b),
            "unchanged": list(set_a & set_b),
            "has_changes": set_a != set_b
        }


def compare_sows(sow_a: SOWInDB, sow_b: SOWInDB) -> SOWComparison:
    """Convenience function for comparing two SOWs"""
    service = SOWComparisonService()
    return service.compare(sow_a, sow_b)
