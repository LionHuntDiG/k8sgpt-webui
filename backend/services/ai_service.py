"""
AI Service
Provides AI-powered analysis and chat functionality
"""

import os
from typing import Dict, Any, Optional, List
import json
import uuid
from datetime import datetime


class AIService:
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.azure_openai_key = os.getenv("AZURE_OPENAI_KEY")
        self.azure_openai_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        self.conversations = {}
        
        # Initialize AI client
        self._init_ai_client()
    
    def _init_ai_client(self):
        """Initialize AI client (OpenAI or Azure OpenAI)"""
        try:
            if self.azure_openai_key and self.azure_openai_endpoint:
                # Use Azure OpenAI
                from openai import AzureOpenAI
                self.client = AzureOpenAI(
                    api_key=self.azure_openai_key,
                    api_version="2024-02-15-preview",
                    azure_endpoint=self.azure_openai_endpoint
                )
                self.model = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4")
                self.use_azure = True
            elif self.openai_api_key:
                # Use OpenAI
                from openai import OpenAI
                self.client = OpenAI(api_key=self.openai_api_key)
                self.model = "gpt-4-turbo-preview"
                self.use_azure = False
            else:
                # No AI configured - use fallback
                self.client = None
                self.model = None
        except ImportError:
            self.client = None
            self.model = None
    
    async def analyze_issue(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get AI-powered insights for an issue:
        - What happened
        - Root cause
        - Auto-generated fix
        - Impact analysis
        """
        if not self.client:
            return self._fallback_analysis(issue)
        
        try:
            prompt = self._build_analysis_prompt(issue)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a Kubernetes expert and SRE assistant. 
                        Analyze Kubernetes issues and provide clear, actionable insights.
                        Format your response as JSON with these fields:
                        - what_happened: Brief description in simple English
                        - root_cause: Technical explanation of the root cause
                        - fix_yaml: YAML configuration to fix the issue
                        - fix_kubectl: kubectl command to fix the issue
                        - impact_analysis: What happens if not fixed
                        - prevention: How to prevent this in the future"""
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                response_format={"type": "json_object"}
            )
            
            insights = json.loads(response.choices[0].message.content)
            
            return {
                **insights,
                "ai_model": self.model,
                "generated_at": datetime.utcnow().isoformat()
            }
        
        except Exception as e:
            print(f"AI analysis failed: {str(e)}")
            return self._fallback_analysis(issue)
    
    def _build_analysis_prompt(self, issue: Dict[str, Any]) -> str:
        """Build prompt for issue analysis"""
        return f"""
Analyze this Kubernetes issue:

**Resource**: {issue['kind']} / {issue['name']}
**Namespace**: {issue['namespace']}
**Error**: {' '.join(issue.get('error', []))}
**Details**: {issue.get('details', 'N/A')}
**Severity**: {issue['severity']}

Provide a comprehensive analysis with fix suggestions in both YAML and kubectl formats.
"""
    
    def _fallback_analysis(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback analysis when AI is not available"""
        error_text = " ".join(issue.get("error", [])).lower()
        
        # Simple rule-based analysis
        if "crashloopbackoff" in error_text or "crash" in error_text:
            return {
                "what_happened": f"The pod {issue['name']} is crashing repeatedly",
                "root_cause": "The container is failing to start or crashes immediately after starting. Common causes: insufficient resources, application bugs, missing dependencies, or misconfiguration.",
                "fix_yaml": """
apiVersion: v1
kind: Pod
metadata:
  name: """ + issue['name'] + """
spec:
  containers:
  - name: app
    resources:
      requests:
        memory: "256Mi"
        cpu: "200m"
      limits:
        memory: "512Mi"
        cpu: "500m"
""",
                "fix_kubectl": f"kubectl set resources deployment {issue.get('parent_object', issue['name']).split('/')[-1]} -c=app --limits=cpu=500m,memory=512Mi",
                "impact_analysis": "Service disruption, failed requests, potential data loss if writes are failing",
                "prevention": "Implement proper resource requests/limits, add liveness/readiness probes, monitor application logs"
            }
        
        elif "imagepullbackoff" in error_text:
            return {
                "what_happened": f"Unable to pull container image for {issue['name']}",
                "root_cause": "Image doesn't exist in registry, wrong image name/tag, or authentication failed",
                "fix_yaml": f"""# Verify image exists:\n# docker pull <image-name>\n# Update deployment with correct image""",
                "fix_kubectl": f"kubectl set image deployment/{issue['name']} app=<correct-image>:<tag>",
                "impact_analysis": "Pod won't start, service unavailable",
                "prevention": "Use image tags from verified registry, implement CI/CD validation, use image pull secrets"
            }
        
        else:
            return {
                "what_happened": issue.get("details", "An issue was detected"),
                "root_cause": "Automated analysis not available. Manual investigation required.",
                "fix_yaml": "# Manual fix required",
                "fix_kubectl": "# Investigate with: kubectl describe " + issue['kind'].lower() + " " + issue['name'],
                "impact_analysis": "Potential service degradation",
                "prevention": "Monitor logs and metrics regularly"
            }
    
    async def chat_query(
        self,
        message: str,
        conversation_id: Optional[str],
        cluster_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Handle chat query with cluster context.
        Natural language interface to Kubernetes troubleshooting.
        """
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
        
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []
        
        # Add user message to conversation
        self.conversations[conversation_id].append({
            "role": "user",
            "content": message
        })
        
        if not self.client:
            response_text = self._fallback_chat_response(message, cluster_context)
        else:
            try:
                # Build context-aware prompt
                system_prompt = self._build_chat_system_prompt(cluster_context)
                
                messages = [
                    {"role": "system", "content": system_prompt}
                ] + self.conversations[conversation_id]
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.7
                )
                
                response_text = response.choices[0].message.content
            except Exception as e:
                print(f"Chat AI failed: {str(e)}")
                response_text = self._fallback_chat_response(message, cluster_context)
        
        # Add assistant response to conversation
        self.conversations[conversation_id].append({
            "role": "assistant",
            "content": response_text
        })
        
        # Extract suggestions and related issues
        suggestions = self._extract_suggestions(response_text)
        related_issues = self._find_related_issues(message, cluster_context)
        
        return {
            "conversation_id": conversation_id,
            "message": response_text,
            "suggestions": suggestions,
            "related_issues": related_issues,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _build_chat_system_prompt(self, cluster_context: Dict[str, Any]) -> str:
        """Build system prompt with cluster context"""
        return f"""You are K8sGPT Cluster Doctor, an expert Kubernetes SRE assistant.

Current Cluster Context:
{json.dumps(cluster_context, indent=2)}

Your role:
- Answer questions about the cluster in simple English
- Provide troubleshooting guidance
- Suggest kubectl commands and YAML fixes
- Explain what's happening and why
- Be concise but thorough

Always include specific kubectl commands when relevant.
Format code blocks with ```yaml or ```bash.
"""
    
    def _fallback_chat_response(self, message: str, cluster_context: Dict[str, Any]) -> str:
        """Fallback chat response when AI is not available"""
        message_lower = message.lower()
        
        if "slow" in message_lower or "performance" in message_lower:
            return """Based on cluster context, here are common causes of slowness:

1. **CPU Throttling** - Check if pods are hitting CPU limits
   ```bash
   kubectl top pods
   ```

2. **Memory Pressure** - Pods may be near memory limits
   ```bash
   kubectl describe nodes | grep -A 5 "Allocated resources"
   ```

3. **Network Issues** - Check service endpoints
   ```bash
   kubectl get endpoints
   ```

Would you like me to investigate a specific service?"""
        
        elif "crash" in message_lower or "failing" in message_lower:
            return """Let me help you troubleshoot the crashes:

1. **Check pod status**
   ```bash
   kubectl get pods --all-namespaces | grep -v Running
   ```

2. **View recent logs**
   ```bash
   kubectl logs <pod-name> --previous
   ```

3. **Check events**
   ```bash
   kubectl get events --sort-by='.lastTimestamp'
   ```

Which pod is crashing?"""
        
        else:
            return f"""I can help you with:
- Troubleshooting issues
- Analyzing performance
- Checking resource usage
- Investigating crashes
- Reviewing configurations

Current cluster status:
- Nodes: {cluster_context.get('overview', {}).get('nodes', {}).get('total', 'N/A')}
- Pods: {cluster_context.get('overview', {}).get('pods', {}).get('total', 'N/A')}

What would you like to investigate?"""
    
    def _extract_suggestions(self, response_text: str) -> List[str]:
        """Extract actionable suggestions from response"""
        suggestions = []
        
        lines = response_text.split('\n')
        for line in lines:
            if line.strip().startswith(('kubectl', '# kubectl')):
                suggestions.append(line.strip('# ').strip())
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def _find_related_issues(self, message: str, cluster_context: Dict[str, Any]) -> List[Dict[str, str]]:
        """Find related issues based on message"""
        # Simple keyword matching
        related = []
        message_lower = message.lower()
        
        issues = cluster_context.get('overview', {}).get('failed_pods', [])
        for issue in issues[:3]:
            if (issue['name'].lower() in message_lower or 
                issue['namespace'].lower() in message_lower):
                related.append({
                    "name": issue['name'],
                    "namespace": issue['namespace'],
                    "status": issue['status']
                })
        
        return related
    
    async def create_github_pr(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create GitHub PR with fix (requires GitHub integration).
        This is a placeholder - implement with GitHub API.
        """
        # TODO: Implement GitHub API integration
        return {
            "status": "not_implemented",
            "message": "GitHub PR creation requires GitHub App setup",
            "instructions": """
To enable GitHub PR creation:
1. Create a GitHub App or use Personal Access Token
2. Set GITHUB_TOKEN environment variable
3. Configure repository webhook
"""
        }
