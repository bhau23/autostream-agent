"""
Lead Capture Tools Module for AutoStream Agent

This module contains the mock API function for capturing leads
and the tool wrapper for LangChain integration.
"""

from typing import Optional, Dict, Any
from datetime import datetime
import json
import os


# Store captured leads for demonstration
CAPTURED_LEADS_FILE = "captured_leads.json"


def mock_lead_capture(name: str, email: str, platform: str) -> Dict[str, Any]:
    """
    Mock API function to capture lead information.
    
    This simulates a real API call that would store lead data
    in a CRM system like HubSpot, Salesforce, etc.
    
    Args:
        name: Lead's full name
        email: Lead's email address
        platform: Content creation platform (YouTube, Instagram, etc.)
        
    Returns:
        Dictionary with capture status and lead details
    """
    # Validate inputs
    if not name or not name.strip():
        return {
            "success": False,
            "error": "Name is required",
            "lead_id": None
        }
    
    if not email or "@" not in email:
        return {
            "success": False,
            "error": "Valid email is required",
            "lead_id": None
        }
    
    if not platform or not platform.strip():
        return {
            "success": False,
            "error": "Platform is required",
            "lead_id": None
        }
    
    # Generate a mock lead ID
    lead_id = f"LEAD-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    # Create lead record
    lead_record = {
        "lead_id": lead_id,
        "name": name.strip(),
        "email": email.strip().lower(),
        "platform": platform.strip(),
        "captured_at": datetime.now().isoformat(),
        "source": "AutoStream AI Agent",
        "status": "new"
    }
    
    # Save to local file (simulating database)
    _save_lead_to_file(lead_record)
    
    # Print success message (as required by assignment)
    print(f"\n{'='*50}")
    print(f"✅ Lead captured successfully: {name}, {email}, {platform}")
    print(f"   Lead ID: {lead_id}")
    print(f"{'='*50}\n")
    
    return {
        "success": True,
        "error": None,
        "lead_id": lead_id,
        "message": f"Lead {name} has been captured successfully!"
    }


def _save_lead_to_file(lead_record: Dict[str, Any]) -> None:
    """
    Save lead record to a JSON file for demonstration purposes.
    
    Args:
        lead_record: Dictionary containing lead information
    """
    leads = []
    
    # Load existing leads if file exists
    if os.path.exists(CAPTURED_LEADS_FILE):
        try:
            with open(CAPTURED_LEADS_FILE, 'r') as f:
                leads = json.load(f)
        except (json.JSONDecodeError, IOError):
            leads = []
    
    # Append new lead
    leads.append(lead_record)
    
    # Save back to file
    with open(CAPTURED_LEADS_FILE, 'w') as f:
        json.dump(leads, f, indent=2)


def get_all_captured_leads() -> list:
    """
    Retrieve all captured leads from the local file.
    
    Returns:
        List of lead records
    """
    if os.path.exists(CAPTURED_LEADS_FILE):
        try:
            with open(CAPTURED_LEADS_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    return []


class LeadCaptureState:
    """
    Manages the state of lead capture process.
    
    Tracks which information has been collected from the user
    and determines when all required fields are present.
    """
    
    def __init__(self):
        """Initialize empty lead capture state."""
        self.name: Optional[str] = None
        self.email: Optional[str] = None
        self.platform: Optional[str] = None
        self.is_capturing: bool = False
    
    def reset(self) -> None:
        """Reset the capture state."""
        self.name = None
        self.email = None
        self.platform = None
        self.is_capturing = False
    
    def update(self, name: Optional[str] = None, 
               email: Optional[str] = None, 
               platform: Optional[str] = None) -> None:
        """
        Update the capture state with new information.
        
        Args:
            name: Lead's name if provided
            email: Lead's email if provided
            platform: Lead's platform if provided
        """
        if name:
            self.name = name
        if email:
            self.email = email
        if platform:
            self.platform = platform
    
    def is_complete(self) -> bool:
        """
        Check if all required information has been collected.
        
        Returns:
            True if name, email, and platform are all present
        """
        return all([self.name, self.email, self.platform])
    
    def get_missing_fields(self) -> list:
        """
        Get list of fields that still need to be collected.
        
        Returns:
            List of missing field names
        """
        missing = []
        if not self.name:
            missing.append("name")
        if not self.email:
            missing.append("email")
        if not self.platform:
            missing.append("creator platform (e.g., YouTube, Instagram, TikTok)")
        return missing
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert state to dictionary.
        
        Returns:
            Dictionary representation of the state
        """
        return {
            "name": self.name,
            "email": self.email,
            "platform": self.platform,
            "is_capturing": self.is_capturing,
            "is_complete": self.is_complete(),
            "missing_fields": self.get_missing_fields()
        }
