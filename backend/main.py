"""
K8sGPT Web Dashboard - FastAPI Backend
Deploys to Azure Container Apps and connects to Kubernetes clusters
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import asyncio
import os
from datetime import datetime
import json

from services.k8s_client import K8sClient
from services.k8sgpt_service import K8sGPTService
from services.ai_service import AIService
from services.graph_builder import GraphBuilder
from services.history_service import HistoryService

app = FastAPI(
    title="K8sGPT Web Dashboard API",
    description="AI-powered Kubernetes troubleshooting dashboard",
    version="1.0.0"
)

# CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
k8s_client = K8sClient()
k8sgpt_service = K8sGPTService()
ai_service = AIService()
graph_builder = GraphBuilder()
history_service = HistoryService()


# Models
class ClusterConfig(BaseModel):
    kubeconfig_content: Optional[str] = None
    service_account_token: Optional[str] = None
    cluster_url: str
    cluster_name: str


class ScanRequest(BaseModel):
    namespaces: Optional[List[str]] = None
    filters: Optional[List[str]] = None  # e.g., ['Pod', 'Deployment']


class ChatMessage(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class RemediationRequest(BaseModel):
    issue_id: str
    action: str  # 'apply', 'create_pr', 'download'


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint for Azure Container Apps"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "cluster_connected": k8s_client.is_connected()
    }


# Cluster Management
@app.post("/api/cluster/connect")
async def connect_cluster(config: ClusterConfig):
    """
    Connect to a Kubernetes cluster using service account token or kubeconfig.
    Recommended: Use service account token for Azure Container Apps.
    """
    try:
        await k8s_client.connect(
            cluster_url=config.cluster_url,
            service_account_token=config.service_account_token,
            kubeconfig_content=config.kubeconfig_content,
            cluster_name=config.cluster_name
        )
        
        # Optionally deploy the cluster agent
        if os.getenv("AUTO_DEPLOY_AGENT", "false").lower() == "true":
            await k8s_client.deploy_cluster_agent()
        
        return {
            "status": "connected",
            "cluster_name": config.cluster_name,
            "cluster_url": config.cluster_url,
            "agent_deployed": os.getenv("AUTO_DEPLOY_AGENT", "false").lower() == "true"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to connect: {str(e)}")


@app.get("/api/cluster/status")
async def get_cluster_status():
    """Get current cluster connection status"""
    if not k8s_client.is_connected():
        raise HTTPException(status_code=503, detail="Not connected to any cluster")
    
    return await k8s_client.get_cluster_info()


@app.post("/api/cluster/deploy-agent")
async def deploy_agent():
    """Deploy K8sGPT cluster agent with read-only RBAC"""
    try:
        result = await k8s_client.deploy_cluster_agent()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to deploy agent: {str(e)}")


# Dashboard Overview
@app.get("/api/dashboard/overview")
async def get_dashboard_overview():
    """
    Get cluster overview:
    - Node health status
    - Namespace health
    - Pod failures
    - Top issues by category
    """
    if not k8s_client.is_connected():
        raise HTTPException(status_code=503, detail="Not connected to cluster")
    
    try:
        overview = await k8s_client.get_cluster_overview()
        issues_summary = await k8sgpt_service.get_issues_summary()
        
        return {
            "cluster": overview,
            "issues": issues_summary,
            "last_updated": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# K8sGPT Scan
@app.post("/api/scan/run")
async def run_scan(request: ScanRequest):
    """
    Run K8sGPT scan on cluster
    Returns: Error → Reason → Suggested fix
    """
    if not k8s_client.is_connected():
        raise HTTPException(status_code=503, detail="Not connected to cluster")
    
    try:
        results = await k8sgpt_service.run_scan(
            namespaces=request.namespaces,
            filters=request.filters
        )
        
        # Save to history
        await history_service.save_scan(results)
        
        return {
            "scan_id": results["scan_id"],
            "timestamp": results["timestamp"],
            "issues": results["issues"],
            "summary": results["summary"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/scan/results")
async def get_scan_results(limit: int = 50, namespace: Optional[str] = None):
    """Get recent scan results with filtering"""
    try:
        results = await k8sgpt_service.get_recent_scans(limit=limit, namespace=namespace)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/scan/results/{scan_id}")
async def get_scan_by_id(scan_id: str):
    """Get detailed scan results by ID"""
    try:
        result = await k8sgpt_service.get_scan_by_id(scan_id)
        if not result:
            raise HTTPException(status_code=404, detail="Scan not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Issue Insights (AI-Powered)
@app.get("/api/issues/{issue_id}/insights")
async def get_issue_insights(issue_id: str):
    """
    Get AI-powered insights for an issue:
    - What happened
    - Root cause in simple English
    - Auto-generated fix (YAML/Helm/Terraform)
    - Impact analysis
    """
    try:
        issue = await k8sgpt_service.get_issue_by_id(issue_id)
        if not issue:
            raise HTTPException(status_code=404, detail="Issue not found")
        
        insights = await ai_service.analyze_issue(issue)
        
        return {
            "issue": issue,
            "insights": insights,
            "generated_at": datetime.utcnow().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# History & Timeline
@app.get("/api/history/timeline")
async def get_timeline(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 100
):
    """
    Get timeline of cluster incidents:
    - When issues appeared
    - When resolved
    - Who resolved them
    """
    try:
        timeline = await history_service.get_timeline(
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        return timeline
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history/incidents")
async def get_incidents(status: Optional[str] = None):
    """Get list of incidents with optional status filter"""
    try:
        incidents = await history_service.get_incidents(status=status)
        return incidents
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Remediation Center
@app.post("/api/remediation/apply")
async def apply_remediation(request: RemediationRequest):
    """
    Apply remediation:
    - 'apply': Apply fix via kubectl
    - 'create_pr': Create PR in GitHub automatically
    - 'download': Download YAML/Helm chart
    """
    try:
        issue = await k8sgpt_service.get_issue_by_id(request.issue_id)
        if not issue:
            raise HTTPException(status_code=404, detail="Issue not found")
        
        if request.action == "apply":
            result = await k8s_client.apply_fix(issue["fix"])
        elif request.action == "create_pr":
            result = await ai_service.create_github_pr(issue)
        elif request.action == "download":
            result = {"yaml": issue["fix"]["yaml"]}
        else:
            raise HTTPException(status_code=400, detail="Invalid action")
        
        # Log remediation
        await history_service.log_remediation(request.issue_id, request.action, result)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/remediation/suggestions")
async def get_remediation_suggestions():
    """Get all autopatch suggestions"""
    try:
        suggestions = await k8sgpt_service.get_autopatch_suggestions()
        return suggestions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Visual Graph
@app.get("/api/graph/cluster")
async def get_cluster_graph(namespace: Optional[str] = None):
    """
    Get visual graph data:
    - Nodes are pods/services
    - Edges show API dependencies
    - Status indicators (red = failing)
    """
    try:
        graph = await graph_builder.build_cluster_graph(namespace=namespace)
        return graph
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Chat UI (Cluster Doctor)
@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """
    WebSocket endpoint for Cluster Doctor chat
    Natural language queries with AI-powered responses
    """
    await websocket.accept()
    conversation_id = None
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message_data = json.loads(data)
            user_message = message_data.get("message", "")
            conversation_id = message_data.get("conversation_id", conversation_id)
            
            if not user_message:
                continue
            
            # Send typing indicator
            await websocket.send_json({"type": "typing", "status": True})
            
            # Process with AI
            response = await ai_service.chat_query(
                message=user_message,
                conversation_id=conversation_id,
                cluster_context=await k8s_client.get_cluster_context()
            )
            
            conversation_id = response["conversation_id"]
            
            # Send response
            await websocket.send_json({
                "type": "message",
                "message": response["message"],
                "conversation_id": conversation_id,
                "suggestions": response.get("suggestions", []),
                "related_issues": response.get("related_issues", []),
                "timestamp": datetime.utcnow().isoformat()
            })
            
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {conversation_id}")
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": f"Error: {str(e)}"
        })


@app.post("/api/chat/message")
async def chat_message(message: ChatMessage):
    """REST endpoint for chat (alternative to WebSocket)"""
    try:
        response = await ai_service.chat_query(
            message=message.message,
            conversation_id=message.conversation_id,
            cluster_context=await k8s_client.get_cluster_context()
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("ENV", "production") == "development"
    )
