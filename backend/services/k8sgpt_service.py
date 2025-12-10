"""
K8sGPT Service
Integrates with K8sGPT for cluster analysis
"""

import subprocess
import json
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
import os


class K8sGPTService:
    def __init__(self):
        self.scan_history = []
        self.issues_db = {}
    
    async def run_scan(
        self,
        namespaces: Optional[List[str]] = None,
        filters: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Run K8sGPT scan on cluster.
        Uses k8sgpt CLI or API to analyze cluster issues.
        """
        scan_id = str(uuid.uuid4())
        timestamp = datetime.utcnow().isoformat()
        
        try:
            # Build k8sgpt command
            cmd = ["k8sgpt", "analyze", "--output", "json"]
            
            if namespaces:
                cmd.extend(["--namespace", ",".join(namespaces)])
            
            if filters:
                cmd.extend(["--filter", ",".join(filters)])
            
            # Add AI backend if configured
            if os.getenv("OPENAI_API_KEY"):
                cmd.extend(["--explain", "--backend", "openai"])
            
            # Run k8sgpt
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode != 0:
                raise Exception(f"k8sgpt failed: {result.stderr}")
            
            # Parse results
            analysis = json.loads(result.stdout) if result.stdout else {"problems": []}
            
            # Process issues
            issues = []
            for problem in analysis.get("problems", []):
                issue_id = str(uuid.uuid4())
                issue = {
                    "id": issue_id,
                    "name": problem.get("name", "Unknown"),
                    "kind": problem.get("kind", "Unknown"),
                    "namespace": problem.get("namespace", "default"),
                    "error": problem.get("error", []),
                    "details": problem.get("details", ""),
                    "severity": self._determine_severity(problem),
                    "category": problem.get("kind", "Unknown"),
                    "parent_object": problem.get("parentObject", ""),
                    "timestamp": timestamp
                }
                
                # Add AI explanation if available
                if "solution" in problem:
                    issue["solution"] = problem["solution"]
                
                issues.append(issue)
                self.issues_db[issue_id] = issue
            
            # Create summary
            summary = {
                "total_issues": len(issues),
                "by_severity": self._count_by_severity(issues),
                "by_category": self._count_by_category(issues),
                "critical_issues": [i for i in issues if i["severity"] == "critical"]
            }
            
            scan_result = {
                "scan_id": scan_id,
                "timestamp": timestamp,
                "issues": issues,
                "summary": summary,
                "namespaces": namespaces or ["all"],
                "filters": filters or ["all"]
            }
            
            self.scan_history.append(scan_result)
            
            return scan_result
        
        except FileNotFoundError:
            # Fallback: simulate scan for demo purposes
            return self._simulate_scan(scan_id, timestamp, namespaces, filters)
        
        except Exception as e:
            raise Exception(f"Scan failed: {str(e)}")
    
    def _simulate_scan(
        self,
        scan_id: str,
        timestamp: str,
        namespaces: Optional[List[str]],
        filters: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Simulate scan results for demo (when k8sgpt not installed)"""
        issues = [
            {
                "id": str(uuid.uuid4()),
                "name": "payment-service-7d9f8c6b-xk4mp",
                "kind": "Pod",
                "namespace": "production",
                "error": ["CrashLoopBackOff: Container payment-service is restarting repeatedly"],
                "details": "Pod has been restarting 47 times in the last hour",
                "severity": "critical",
                "category": "Pod",
                "parent_object": "Deployment/payment-service",
                "timestamp": timestamp,
                "solution": "CPU limits too low. Increase from 200m to 500m."
            },
            {
                "id": str(uuid.uuid4()),
                "name": "frontend-deployment",
                "kind": "Deployment",
                "namespace": "production",
                "error": ["ImagePullBackOff: Failed to pull image 'frontend:v2.3.1'"],
                "details": "Image not found in registry",
                "severity": "high",
                "category": "Deployment",
                "parent_object": "",
                "timestamp": timestamp,
                "solution": "Image tag 'v2.3.1' does not exist. Use 'v2.3.0' or build the image."
            },
            {
                "id": str(uuid.uuid4()),
                "name": "redis-master",
                "kind": "Service",
                "namespace": "cache",
                "error": ["No endpoints available"],
                "details": "Service has no backing pods",
                "severity": "medium",
                "category": "Service",
                "parent_object": "",
                "timestamp": timestamp,
                "solution": "Scale up the redis deployment: kubectl scale deployment redis --replicas=3"
            }
        ]
        
        for issue in issues:
            self.issues_db[issue["id"]] = issue
        
        summary = {
            "total_issues": len(issues),
            "by_severity": self._count_by_severity(issues),
            "by_category": self._count_by_category(issues),
            "critical_issues": [i for i in issues if i["severity"] == "critical"]
        }
        
        scan_result = {
            "scan_id": scan_id,
            "timestamp": timestamp,
            "issues": issues,
            "summary": summary,
            "namespaces": namespaces or ["all"],
            "filters": filters or ["all"],
            "demo_mode": True
        }
        
        self.scan_history.append(scan_result)
        return scan_result
    
    def _determine_severity(self, problem: Dict[str, Any]) -> str:
        """Determine issue severity"""
        error_text = " ".join(problem.get("error", [])).lower()
        
        if any(term in error_text for term in ["crash", "failed", "error", "down"]):
            return "critical"
        elif any(term in error_text for term in ["warning", "pending", "backoff"]):
            return "high"
        elif any(term in error_text for term in ["deprecated", "inefficient"]):
            return "medium"
        else:
            return "low"
    
    def _count_by_severity(self, issues: List[Dict[str, Any]]) -> Dict[str, int]:
        """Count issues by severity"""
        severity_count = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for issue in issues:
            severity_count[issue["severity"]] += 1
        return severity_count
    
    def _count_by_category(self, issues: List[Dict[str, Any]]) -> Dict[str, int]:
        """Count issues by category"""
        category_count = {}
        for issue in issues:
            category = issue["category"]
            category_count[category] = category_count.get(category, 0) + 1
        return category_count
    
    async def get_recent_scans(
        self,
        limit: int = 50,
        namespace: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get recent scan results"""
        scans = self.scan_history[-limit:]
        
        if namespace:
            scans = [
                s for s in scans 
                if namespace in s.get("namespaces", []) or "all" in s.get("namespaces", [])
            ]
        
        return list(reversed(scans))
    
    async def get_scan_by_id(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Get scan by ID"""
        for scan in self.scan_history:
            if scan["scan_id"] == scan_id:
                return scan
        return None
    
    async def get_issue_by_id(self, issue_id: str) -> Optional[Dict[str, Any]]:
        """Get issue by ID"""
        return self.issues_db.get(issue_id)
    
    async def get_issues_summary(self) -> Dict[str, Any]:
        """Get summary of all current issues"""
        all_issues = list(self.issues_db.values())
        
        return {
            "total": len(all_issues),
            "by_severity": self._count_by_severity(all_issues),
            "by_category": self._count_by_category(all_issues),
            "recent": all_issues[-10:]
        }
    
    async def get_autopatch_suggestions(self) -> List[Dict[str, Any]]:
        """Get autopatch suggestions for issues"""
        suggestions = []
        
        for issue in self.issues_db.values():
            if "solution" in issue and issue["severity"] in ["critical", "high"]:
                suggestions.append({
                    "issue_id": issue["id"],
                    "issue_name": issue["name"],
                    "severity": issue["severity"],
                    "solution": issue["solution"],
                    "auto_applicable": self._is_auto_applicable(issue),
                    "risk_level": self._assess_risk(issue)
                })
        
        return suggestions
    
    def _is_auto_applicable(self, issue: Dict[str, Any]) -> bool:
        """Check if fix can be auto-applied"""
        # Simple heuristic: resource adjustments are safe to auto-apply
        solution = issue.get("solution", "").lower()
        safe_keywords = ["scale", "increase", "adjust", "update limits"]
        return any(keyword in solution for keyword in safe_keywords)
    
    def _assess_risk(self, issue: Dict[str, Any]) -> str:
        """Assess risk level of applying fix"""
        if issue["category"] in ["Pod", "Deployment"]:
            return "low"
        elif issue["category"] in ["Service", "ConfigMap"]:
            return "medium"
        else:
            return "high"
