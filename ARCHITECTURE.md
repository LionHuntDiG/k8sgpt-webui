# K8sGPT Web Dashboard - Architecture Documentation

## System Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    Azure Cloud Environment                       │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │         Azure Container Apps Environment                  │  │
│  │                                                            │  │
│  │  ┌─────────────────┐         ┌──────────────────────┐   │  │
│  │  │   Frontend      │         │     Backend          │   │  │
│  │  │   Container     │◄───────►│     Container        │   │  │
│  │  │   (React SPA)   │  HTTPS  │   (FastAPI + K8s)    │   │  │
│  │  │                 │         │                      │   │  │
│  │  │  - Dashboard    │         │  - K8s Client        │   │  │
│  │  │  - Chat UI      │         │  - K8sGPT Service    │   │  │
│  │  │  - Graph View   │         │  - AI Service        │   │  │
│  │  └─────────────────┘         └──────────┬───────────┘   │  │
│  │                                          │               │  │
│  └──────────────────────────────────────────┼───────────────┘  │
│                                             │                   │
│  ┌─────────────────────┐                   │                   │
│  │  Azure OpenAI       │◄──────────────────┤                   │
│  │  (GPT-4)            │       API         │                   │
│  └─────────────────────┘                   │                   │
│                                             │                   │
│  ┌─────────────────────┐                   │                   │
│  │  Azure Container    │◄──────────────────┘                   │
│  │  Registry (ACR)     │    Image Pull                         │
│  └─────────────────────┘                                       │
└─────────────────────────────────────────────────────────────────┘
                                              │
                         Service Account Token│ (Read-Only RBAC)
                                              ▼
                              ┌───────────────────────────┐
                              │    Kubernetes Cluster     │
                              │        (AKS / Any)        │
                              │                           │
                              │  ┌─────────────────────┐ │
                              │  │  K8sGPT Agent       │ │
                              │  │  (Optional Pod)     │ │
                              │  │  - Read-Only RBAC   │ │
                              │  │  - Real-time Watch  │ │
                              │  └─────────────────────┘ │
                              │                           │
                              │  ┌─────────────────────┐ │
                              │  │  Your Applications  │ │
                              │  │  (Pods, Services,   │ │
                              │  │   Deployments)      │ │
                              │  └─────────────────────┘ │
                              └───────────────────────────┘
```

## Component Details

### Backend (FastAPI)

**Technology Stack:**
- FastAPI 0.109.0
- Python 3.11
- Kubernetes Python Client 29.0.0
- OpenAI SDK 1.12.0

**Services:**
1. **k8s_client.py** - Kubernetes API integration
   - Service account authentication
   - Cluster querying
   - Agent deployment
   - RBAC management

2. **k8sgpt_service.py** - K8sGPT integration
   - Automated cluster scanning
   - Issue detection
   - Severity classification
   - Historical tracking

3. **ai_service.py** - AI-powered analysis
   - Azure OpenAI integration
   - Issue explanation generation
   - Chat functionality
   - Fix recommendations

4. **graph_builder.py** - Dependency graph
   - Resource relationship mapping
   - Visual graph generation
   - Status tracking

5. **history_service.py** - Audit & timeline
   - Incident tracking
   - Remediation logging
   - Timeline generation

### Frontend (React + TypeScript)

**Technology Stack:**
- React 18.2.0
- TypeScript 5.3.3
- Vite 5.0.11
- TailwindCSS 3.4.1
- React Query (TanStack Query)

**Key Pages:**
1. **Dashboard** - Cluster overview with health metrics
2. **Scan Results** - K8sGPT analysis results
3. **Issue Details** - AI-powered deep-dive
4. **Timeline** - Historical incident view
5. **Remediation** - Fix application center
6. **Chat** - Conversational troubleshooting
7. **Graph** - Visual dependency explorer

## Data Flow

### 1. Cluster Scanning
```
User → Frontend → Backend API → K8sGPT Service
                                     ↓
                              K8s Cluster Scan
                                     ↓
                            Issue Detection & AI Analysis
                                     ↓
                              History Service (Save)
                                     ↓
                            Return Results to Frontend
```

### 2. Chat Interaction
```
User Question → Frontend → Backend API → AI Service
                                            ↓
                                    Azure OpenAI API
                                            ↓
                                  K8s Context Injection
                                            ↓
                                   Generate Response
                                            ↓
                                  Return to Frontend
```

### 3. Remediation
```
User Selects Fix → Frontend → Backend API → K8s Client
                                                ↓
                                         Apply YAML/Patch
                                                ↓
                                      History Service (Log)
                                                ↓
                                      Return Status
```

## Security Architecture

### Authentication Flow

**Service Account Method (Recommended):**
```
1. Create ServiceAccount in K8s cluster
2. Assign ClusterRole with read-only permissions
3. Generate long-lived token
4. Store token in Azure Container App secrets
5. Backend uses token for all K8s API calls
```

### RBAC Permissions

**K8sGPT Service Account ClusterRole:**
```yaml
- apiGroups: [""]
  resources: [pods, services, nodes, namespaces, events, configmaps]
  verbs: [get, list, watch]
- apiGroups: [apps]
  resources: [deployments, statefulsets, daemonsets]
  verbs: [get, list, watch]
```

**Write Operations (Optional):**
- Separate permission set for remediation
- Manual approval workflow
- Audit logging required

### Secret Management

**Azure Key Vault Integration (Recommended):**
```
Container App → Azure Key Vault → Secrets
  ↓
- K8s Service Account Token
- Azure OpenAI API Key
- GitHub Token (for PR creation)
```

## Scalability

### Auto-scaling Configuration

**Backend Container:**
- Min: 1 replica
- Max: 5 replicas
- CPU: 250m - 1000m
- Memory: 512Mi - 1Gi
- Scale trigger: CPU > 70%

**Frontend Container:**
- Min: 1 replica
- Max: 3 replicas
- CPU: 100m - 500m
- Memory: 128Mi - 256Mi
- Scale trigger: HTTP requests

## Deployment Options

### Option 1: Azure Container Apps (Recommended)
✅ Fully managed
✅ Auto-scaling
✅ Built-in load balancing
✅ Easy secrets management
✅ Azure integration

### Option 2: AKS (Advanced)
✅ Full Kubernetes control
✅ Custom networking
✅ Advanced monitoring
⚠️ More complex setup

### Option 3: Docker Compose (Development)
✅ Quick local testing
✅ Easy debugging
⚠️ Not for production

## Monitoring & Observability

### Application Insights Integration
- Request tracking
- Error logging
- Performance metrics
- Custom events

### Health Checks
- Backend: `GET /health`
- Frontend: `GET /health`
- Kubernetes liveness/readiness probes

### Logging
- Structured JSON logs
- Azure Log Analytics
- Query with KQL

## Cost Optimization

### Estimated Monthly Costs (Azure)

**Small Deployment (1-2 teams):**
- Container Apps: ~$30/month
- Azure OpenAI: ~$50/month (GPT-4)
- ACR: ~$5/month
- **Total: ~$85/month**

**Medium Deployment (5-10 teams):**
- Container Apps: ~$100/month
- Azure OpenAI: ~$200/month
- ACR: ~$10/month
- **Total: ~$310/month**

### Cost Saving Tips
1. Use Azure OpenAI vs OpenAI public API (2-3x cheaper)
2. Set aggressive scale-to-zero policies
3. Use consumption-based Container Apps tier
4. Cache AI responses for common queries
5. Implement request throttling

## Future Enhancements

### Phase 2 Features
- [ ] Multi-cluster support
- [ ] Custom alert rules
- [ ] Slack/Teams integration
- [ ] Automated remediation workflows
- [ ] Cost analysis integration
- [ ] Security scanning (Trivy)
- [ ] GitOps integration

### Phase 3 Features
- [ ] Multi-tenancy
- [ ] Custom plugins
- [ ] Advanced analytics
- [ ] Predictive issue detection
- [ ] Capacity planning
