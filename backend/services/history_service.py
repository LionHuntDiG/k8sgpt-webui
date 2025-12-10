"""
History Service
Tracks incident timeline and audit log
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid


class HistoryService:
    def __init__(self):
        self.scans = []
        self.incidents = []
        self.remediations = []
    
    async def save_scan(self, scan_result: Dict[str, Any]):
        """Save scan result to history"""
        self.scans.append({
            **scan_result,
            "saved_at": datetime.utcnow().isoformat()
        })
        
        # Create incidents for new critical issues
        for issue in scan_result.get("issues", []):
            if issue["severity"] == "critical":
                await self._create_incident(issue)
    
    async def _create_incident(self, issue: Dict[str, Any]):
        """Create incident record"""
        incident_id = str(uuid.uuid4())
        
        # Check if incident already exists for this issue
        existing = next(
            (inc for inc in self.incidents 
             if inc["issue_name"] == issue["name"] and inc["status"] == "open"),
            None
        )
        
        if not existing:
            self.incidents.append({
                "incident_id": incident_id,
                "issue_id": issue["id"],
                "issue_name": issue["name"],
                "namespace": issue["namespace"],
                "severity": issue["severity"],
                "status": "open",
                "created_at": datetime.utcnow().isoformat(),
                "resolved_at": None,
                "resolved_by": None,
                "resolution": None
            })
    
    async def get_timeline(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get timeline of events:
        - Issues detected
        - Issues resolved
        - Remediations applied
        """
        timeline = []
        
        # Add scan events
        for scan in self.scans[-limit:]:
            timeline.append({
                "type": "scan",
                "timestamp": scan["timestamp"],
                "description": f"Scan completed: {scan['summary']['total_issues']} issues found",
                "details": scan["summary"]
            })
        
        # Add incident events
        for incident in self.incidents:
            timeline.append({
                "type": "incident_created",
                "timestamp": incident["created_at"],
                "description": f"Incident: {incident['issue_name']}",
                "details": incident
            })
            
            if incident["resolved_at"]:
                timeline.append({
                    "type": "incident_resolved",
                    "timestamp": incident["resolved_at"],
                    "description": f"Resolved: {incident['issue_name']}",
                    "resolved_by": incident["resolved_by"],
                    "details": incident
                })
        
        # Add remediation events
        for remediation in self.remediations:
            timeline.append({
                "type": "remediation",
                "timestamp": remediation["timestamp"],
                "description": f"Applied fix: {remediation['action']}",
                "details": remediation
            })
        
        # Sort by timestamp
        timeline.sort(key=lambda x: x["timestamp"], reverse=True)
        
        # Filter by date range
        if start_date:
            timeline = [e for e in timeline if e["timestamp"] >= start_date]
        if end_date:
            timeline = [e for e in timeline if e["timestamp"] <= end_date]
        
        return timeline[:limit]
    
    async def get_incidents(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get incidents with optional status filter"""
        incidents = self.incidents
        
        if status:
            incidents = [inc for inc in incidents if inc["status"] == status]
        
        return sorted(incidents, key=lambda x: x["created_at"], reverse=True)
    
    async def log_remediation(
        self,
        issue_id: str,
        action: str,
        result: Dict[str, Any]
    ):
        """Log remediation action"""
        self.remediations.append({
            "remediation_id": str(uuid.uuid4()),
            "issue_id": issue_id,
            "action": action,
            "result": result,
            "timestamp": datetime.utcnow().isoformat(),
            "user": "system"  # TODO: Add user tracking
        })
        
        # Mark incident as resolved if action was successful
        if result.get("status") == "applied":
            for incident in self.incidents:
                if incident["issue_id"] == issue_id and incident["status"] == "open":
                    incident["status"] = "resolved"
                    incident["resolved_at"] = datetime.utcnow().isoformat()
                    incident["resolved_by"] = "system"
                    incident["resolution"] = f"Auto-remediation: {action}"
    
    async def resolve_incident(
        self,
        incident_id: str,
        resolved_by: str,
        resolution: str
    ):
        """Manually resolve an incident"""
        for incident in self.incidents:
            if incident["incident_id"] == incident_id:
                incident["status"] = "resolved"
                incident["resolved_at"] = datetime.utcnow().isoformat()
                incident["resolved_by"] = resolved_by
                incident["resolution"] = resolution
                return incident
        
        return None
