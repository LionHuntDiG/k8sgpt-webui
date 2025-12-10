"""
Kubernetes Client Service
Handles connection to K8s cluster and cluster operations
"""

from kubernetes import client, config
from kubernetes.client.rest import ApiException
import yaml
import base64
from typing import Optional, Dict, Any, List
import tempfile
import os
from datetime import datetime


class K8sClient:
    def __init__(self):
        self.api_client = None
        self.v1 = None
        self.apps_v1 = None
        self.cluster_name = None
        self.connected = False
    
    async def connect(
        self,
        cluster_url: str,
        service_account_token: Optional[str] = None,
        kubeconfig_content: Optional[str] = None,
        cluster_name: str = "default"
    ):
        """
        Connect to Kubernetes cluster.
        Priority: service_account_token > kubeconfig_content
        """
        try:
            if service_account_token:
                # Use service account token (recommended for Azure Container Apps)
                configuration = client.Configuration()
                configuration.host = cluster_url
                configuration.api_key = {"authorization": f"Bearer {service_account_token}"}
                configuration.verify_ssl = True
                
                # Optional: Load CA cert from environment
                ca_cert_path = os.getenv("K8S_CA_CERT_PATH")
                if ca_cert_path and os.path.exists(ca_cert_path):
                    configuration.ssl_ca_cert = ca_cert_path
                
                self.api_client = client.ApiClient(configuration)
            
            elif kubeconfig_content:
                # Use kubeconfig (for development/testing)
                with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.yaml') as f:
                    f.write(kubeconfig_content)
                    kubeconfig_path = f.name
                
                config.load_kube_config(config_file=kubeconfig_path)
                self.api_client = client.ApiClient()
                os.unlink(kubeconfig_path)
            
            else:
                # Try in-cluster config (if running inside K8s)
                config.load_incluster_config()
                self.api_client = client.ApiClient()
            
            # Initialize API clients
            self.v1 = client.CoreV1Api(self.api_client)
            self.apps_v1 = client.AppsV1Api(self.api_client)
            self.cluster_name = cluster_name
            self.connected = True
            
            # Test connection
            await self._test_connection()
            
            return {"status": "connected", "cluster": cluster_name}
        
        except Exception as e:
            self.connected = False
            raise Exception(f"Failed to connect to cluster: {str(e)}")
    
    async def _test_connection(self):
        """Test cluster connectivity"""
        try:
            self.v1.list_namespace(limit=1)
        except Exception as e:
            raise Exception(f"Connection test failed: {str(e)}")
    
    def is_connected(self) -> bool:
        return self.connected
    
    async def get_cluster_info(self) -> Dict[str, Any]:
        """Get cluster information"""
        try:
            version_info = self.v1.get_api_resources()
            nodes = self.v1.list_node()
            namespaces = self.v1.list_namespace()
            
            return {
                "cluster_name": self.cluster_name,
                "connected": True,
                "nodes_count": len(nodes.items),
                "namespaces_count": len(namespaces.items),
                "nodes": [
                    {
                        "name": node.metadata.name,
                        "status": self._get_node_status(node),
                        "version": node.status.node_info.kubelet_version
                    }
                    for node in nodes.items
                ]
            }
        except Exception as e:
            raise Exception(f"Failed to get cluster info: {str(e)}")
    
    async def get_cluster_overview(self) -> Dict[str, Any]:
        """Get comprehensive cluster overview"""
        try:
            nodes = self.v1.list_node()
            namespaces = self.v1.list_namespace()
            pods = self.v1.list_pod_for_all_namespaces()
            
            # Node health
            node_health = {
                "total": len(nodes.items),
                "ready": sum(1 for node in nodes.items if self._is_node_ready(node)),
                "not_ready": sum(1 for node in nodes.items if not self._is_node_ready(node))
            }
            
            # Pod health
            pod_status = {
                "total": len(pods.items),
                "running": sum(1 for pod in pods.items if pod.status.phase == "Running"),
                "pending": sum(1 for pod in pods.items if pod.status.phase == "Pending"),
                "failed": sum(1 for pod in pods.items if pod.status.phase == "Failed"),
                "unknown": sum(1 for pod in pods.items if pod.status.phase == "Unknown")
            }
            
            # Namespace health
            namespace_health = []
            for ns in namespaces.items:
                ns_pods = [p for p in pods.items if p.metadata.namespace == ns.metadata.name]
                namespace_health.append({
                    "name": ns.metadata.name,
                    "pod_count": len(ns_pods),
                    "healthy": sum(1 for p in ns_pods if p.status.phase == "Running"),
                    "unhealthy": sum(1 for p in ns_pods if p.status.phase in ["Failed", "Unknown", "Pending"])
                })
            
            # Failed pods
            failed_pods = [
                {
                    "name": pod.metadata.name,
                    "namespace": pod.metadata.namespace,
                    "status": pod.status.phase,
                    "reason": pod.status.reason or "Unknown",
                    "message": pod.status.message or ""
                }
                for pod in pods.items
                if pod.status.phase in ["Failed", "Unknown"] or 
                   any(cs.state.waiting and cs.state.waiting.reason in ["CrashLoopBackOff", "ImagePullBackOff"] 
                       for cs in (pod.status.container_statuses or []))
            ]
            
            return {
                "nodes": node_health,
                "pods": pod_status,
                "namespaces": namespace_health,
                "failed_pods": failed_pods,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        except Exception as e:
            raise Exception(f"Failed to get cluster overview: {str(e)}")
    
    def _is_node_ready(self, node) -> bool:
        """Check if node is ready"""
        for condition in node.status.conditions:
            if condition.type == "Ready":
                return condition.status == "True"
        return False
    
    def _get_node_status(self, node) -> str:
        """Get node status"""
        return "Ready" if self._is_node_ready(node) else "NotReady"
    
    async def deploy_cluster_agent(self) -> Dict[str, Any]:
        """
        Deploy K8sGPT cluster agent with read-only RBAC.
        This agent runs inside the cluster and provides real-time monitoring.
        """
        agent_yaml = self._get_agent_manifest()
        
        try:
            # Create namespace
            try:
                self.v1.create_namespace(
                    body=client.V1Namespace(
                        metadata=client.V1ObjectMeta(name="k8sgpt-system")
                    )
                )
            except ApiException as e:
                if e.status != 409:  # Ignore if already exists
                    raise
            
            # Apply service account, role, rolebinding
            for resource in yaml.safe_load_all(agent_yaml):
                kind = resource["kind"]
                
                if kind == "ServiceAccount":
                    try:
                        self.v1.create_namespaced_service_account(
                            namespace="k8sgpt-system",
                            body=resource
                        )
                    except ApiException as e:
                        if e.status == 409:
                            self.v1.patch_namespaced_service_account(
                                name=resource["metadata"]["name"],
                                namespace="k8sgpt-system",
                                body=resource
                            )
                
                elif kind == "ClusterRole":
                    rbac_v1 = client.RbacAuthorizationV1Api(self.api_client)
                    try:
                        rbac_v1.create_cluster_role(body=resource)
                    except ApiException as e:
                        if e.status == 409:
                            rbac_v1.patch_cluster_role(
                                name=resource["metadata"]["name"],
                                body=resource
                            )
                
                elif kind == "ClusterRoleBinding":
                    rbac_v1 = client.RbacAuthorizationV1Api(self.api_client)
                    try:
                        rbac_v1.create_cluster_role_binding(body=resource)
                    except ApiException as e:
                        if e.status == 409:
                            rbac_v1.patch_cluster_role_binding(
                                name=resource["metadata"]["name"],
                                body=resource
                            )
                
                elif kind == "Deployment":
                    try:
                        self.apps_v1.create_namespaced_deployment(
                            namespace="k8sgpt-system",
                            body=resource
                        )
                    except ApiException as e:
                        if e.status == 409:
                            self.apps_v1.patch_namespaced_deployment(
                                name=resource["metadata"]["name"],
                                namespace="k8sgpt-system",
                                body=resource
                            )
            
            return {
                "status": "deployed",
                "namespace": "k8sgpt-system",
                "agent": "k8sgpt-agent"
            }
        
        except Exception as e:
            raise Exception(f"Failed to deploy agent: {str(e)}")
    
    def _get_agent_manifest(self) -> str:
        """Get K8sGPT agent manifest with read-only RBAC"""
        return """
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: k8sgpt-agent
  namespace: k8sgpt-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: k8sgpt-agent-reader
rules:
- apiGroups: [""]
  resources: ["pods", "services", "nodes", "namespaces", "events", "configmaps", "secrets", "persistentvolumes", "persistentvolumeclaims"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["apps"]
  resources: ["deployments", "statefulsets", "daemonsets", "replicasets"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["batch"]
  resources: ["jobs", "cronjobs"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["networking.k8s.io"]
  resources: ["ingresses", "networkpolicies"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["metrics.k8s.io"]
  resources: ["pods", "nodes"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: k8sgpt-agent-reader-binding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: k8sgpt-agent-reader
subjects:
- kind: ServiceAccount
  name: k8sgpt-agent
  namespace: k8sgpt-system
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: k8sgpt-agent
  namespace: k8sgpt-system
spec:
  replicas: 1
  selector:
    matchLabels:
      app: k8sgpt-agent
  template:
    metadata:
      labels:
        app: k8sgpt-agent
    spec:
      serviceAccountName: k8sgpt-agent
      containers:
      - name: agent
        image: ghcr.io/k8sgpt-ai/k8sgpt:latest
        command: ["k8sgpt", "serve"]
        env:
        - name: K8SGPT_MODEL
          value: "gpt-4"
        - name: K8SGPT_BACKEND
          value: "openai"
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: k8sgpt-config
              key: openai-api-key
              optional: true
        ports:
        - containerPort: 8080
          name: http
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
"""
    
    async def apply_fix(self, fix_config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply a fix to the cluster"""
        try:
            yaml_content = fix_config.get("yaml", "")
            resources = list(yaml.safe_load_all(yaml_content))
            
            applied = []
            for resource in resources:
                kind = resource["kind"]
                namespace = resource["metadata"].get("namespace", "default")
                name = resource["metadata"]["name"]
                
                # Apply based on resource type
                if kind == "Pod":
                    self.v1.create_namespaced_pod(namespace=namespace, body=resource)
                elif kind == "Deployment":
                    self.apps_v1.patch_namespaced_deployment(
                        name=name, namespace=namespace, body=resource
                    )
                # Add more resource types as needed
                
                applied.append(f"{kind}/{name}")
            
            return {
                "status": "applied",
                "resources": applied
            }
        
        except Exception as e:
            raise Exception(f"Failed to apply fix: {str(e)}")
    
    async def get_cluster_context(self) -> Dict[str, Any]:
        """Get current cluster context for AI analysis"""
        try:
            overview = await self.get_cluster_overview()
            return {
                "cluster_name": self.cluster_name,
                "overview": overview,
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {"error": str(e)}
