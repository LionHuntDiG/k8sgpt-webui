# K8sGPT Web Dashboard

🚀 AI-Powered Kubernetes Troubleshooting Dashboard for Azure Container Apps

[![Azure Container Apps](https://img.shields.io/badge/Azure-Container%20Apps-blue)](https://azure.microsoft.com/en-us/products/container-apps/)
[![K8sGPT](https://img.shields.io/badge/K8sGPT-Powered-green)](https://k8sgpt.ai/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 🎯 Features

### 🧩 1. Cluster Overview Dashboard
- Real-time node health status
- Namespace health monitoring
- Pod failures and alerts
- Top issues categorized by severity
- Beautiful Grafana-style UI

### 🔍 2. K8sGPT Scan Results
- Automated cluster analysis
- Error → Reason → Suggested fix workflow
- Severity indicators (Critical, High, Medium, Low)
- Direct links to Kubernetes objects
- Historical scan comparison

### 🧠 3. AI-Powered Issue Insights
- **What happened**: Simple English explanations
- **Root cause analysis**: Technical deep-dive
- **Auto-generated fixes**: YAML, Helm, or Terraform
- **Impact analysis**: "What if you don't fix this?"
- **Prevention tips**: Best practices

### 📊 4. History & Timeline
- Complete incident timeline
- Issue lifecycle tracking (detected → resolved)
- Remediation audit log
- Performance trends

### 🔧 5. Remediation Center
- One-click kubectl apply fixes
- Auto-create GitHub PRs for fixes
- Download YAML/Helm charts
- Risk assessment for each fix

### 💬 6. Cluster Doctor (ChatGPT-powered)
**Natural language troubleshooting:**
```
User: "Why is the payment service slow?"
AI: "K8sGPT detected CPU throttling. Your containers are hitting 
     the 200m CPU limit. Suggested fix → Increase to 500m."
```

### 📈 7. Visual Cluster Graph
- Force-directed dependency graph
- Nodes = Pods, Services, Deployments
- Edges = API dependencies
- Color-coded health status (🟢 green = healthy, 🔴 red = failing)
- Interactive exploration

---

## 🏗️ Architecture

### **Recommended Approach for Azure**

```
┌─────────────────────────────────────────────────────┐
│          Azure Container Apps Environment            │
│                                                       │
│  ┌──────────────┐          ┌──────────────────┐    │
│  │   Frontend   │◄────────►│    Backend       │    │
│  │ (React SPA)  │          │  (FastAPI + K8s  │    │
│  │              │          │   Client)        │    │
│  └──────────────┘          └────────┬─────────┘    │
│                                     │               │
└─────────────────────────────────────┼───────────────┘
                                      │
                                      │ Service Account Token
                                      │ (Secure Authentication)
                                      ▼
                              ┌───────────────┐
                              │  AKS Cluster  │
                              │               │
                              │  ┌─────────┐  │
                              │  │K8sGPT   │  │
                              │  │Agent    │  │
                              │  │(Optional)│  │
                              │  └─────────┘  │
                              └───────────────┘
```

### **Key Design Decisions**

1. **Service Account Authentication** (✅ Recommended)
   - More secure than embedding kubeconfig
   - Works seamlessly with Azure Container Apps
   - RBAC-controlled read-only access

2. **In-Cluster Agent** (⚡ Optional but powerful)
   - Lightweight pod with read-only RBAC
   - Real-time cluster monitoring
   - Auto-deployed via the dashboard

3. **Azure OpenAI Integration** (🧠 Recommended for production)
   - Lower latency vs. OpenAI public API
   - Data residency in Azure
   - Better cost control

---

## 🚀 Quick Start

### Prerequisites

- **Azure CLI** installed
- **Docker** installed
- **kubectl** configured
- **Azure Container Registry** (ACR)
- **Azure OpenAI** or OpenAI API key
- **Kubernetes cluster** (AKS or any K8s)

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/k8sgpt-webui.git
cd k8sgpt-webui
```

### 2. Configure Environment

#### Backend Configuration
```bash
cd backend
cp .env.example .env
# Edit .env with your values:
# - K8S_CLUSTER_URL
# - K8S_SERVICE_ACCOUNT_TOKEN (or use kubeconfig for dev)
# - AZURE_OPENAI_KEY and AZURE_OPENAI_ENDPOINT
```

#### Frontend Configuration
```bash
cd frontend
echo "VITE_API_URL=http://localhost:8000" > .env
```

### 3. Local Development

#### Using Docker Compose (Easiest)
```bash
# From project root
docker-compose up --build
```

Access:
- Frontend: http://localhost
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

#### Or run separately:

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## 📦 Azure Container Apps Deployment

### Step 1: Create Azure Resources

```bash
# Variables
RESOURCE_GROUP="k8sgpt-rg"
LOCATION="eastus"
ACR_NAME="k8sgptacr"
CONTAINER_APP_ENV="k8sgpt-env"

# Create resource group
az group create --name $RESOURCE_GROUP --location $LOCATION

# Create Azure Container Registry
az acr create --resource-group $RESOURCE_GROUP \
  --name $ACR_NAME --sku Basic

# Create Container Apps environment
az containerapp env create \
  --name $CONTAINER_APP_ENV \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION
```

### Step 2: Build and Push Images

```bash
# Login to ACR
az acr login --name $ACR_NAME

# Build and push backend
cd backend
docker build -t $ACR_NAME.azurecr.io/k8sgpt-backend:latest .
docker push $ACR_NAME.azurecr.io/k8sgpt-backend:latest

# Build and push frontend
cd ../frontend
docker build -t $ACR_NAME.azurecr.io/k8sgpt-frontend:latest .
docker push $ACR_NAME.azurecr.io/k8sgpt-frontend:latest
```

### Step 3: Get Kubernetes Service Account Token

```bash
# Create service account in your K8s cluster
kubectl create namespace k8sgpt-webui
kubectl apply -f azure-containerapp.yaml

# Get the service account token
SECRET_NAME=$(kubectl get serviceaccount k8sgpt-sa -n k8sgpt-webui -o jsonpath='{.secrets[0].name}')
TOKEN=$(kubectl get secret $SECRET_NAME -n k8sgpt-webui -o jsonpath='{.data.token}' | base64 --decode)

echo "Service Account Token: $TOKEN"
```

### Step 4: Deploy Backend Container App

```bash
az containerapp create \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --environment $CONTAINER_APP_ENV \
  --image $ACR_NAME.azurecr.io/k8sgpt-backend:latest \
  --target-port 8000 \
  --ingress external \
  --registry-server $ACR_NAME.azurecr.io \
  --secrets \
    k8s-token="$TOKEN" \
    azure-openai-key="YOUR_AZURE_OPENAI_KEY" \
    azure-openai-endpoint="https://YOUR_RESOURCE.openai.azure.com/" \
  --env-vars \
    K8S_CLUSTER_URL="https://YOUR-AKS-CLUSTER.region.azmk8s.io:443" \
    K8S_SERVICE_ACCOUNT_TOKEN=secretref:k8s-token \
    AZURE_OPENAI_KEY=secretref:azure-openai-key \
    AZURE_OPENAI_ENDPOINT=secretref:azure-openai-endpoint \
    AZURE_OPENAI_DEPLOYMENT="gpt-4" \
  --cpu 0.5 --memory 1.0Gi \
  --min-replicas 1 --max-replicas 5

# Get backend URL
BACKEND_URL=$(az containerapp show \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn -o tsv)

echo "Backend URL: https://$BACKEND_URL"
```

### Step 5: Deploy Frontend Container App

```bash
az containerapp create \
  --name k8sgpt-frontend \
  --resource-group $RESOURCE_GROUP \
  --environment $CONTAINER_APP_ENV \
  --image $ACR_NAME.azurecr.io/k8sgpt-frontend:latest \
  --target-port 80 \
  --ingress external \
  --registry-server $ACR_NAME.azurecr.io \
  --env-vars \
    VITE_API_URL="https://$BACKEND_URL" \
  --cpu 0.25 --memory 0.5Gi \
  --min-replicas 1 --max-replicas 3

# Get frontend URL
FRONTEND_URL=$(az containerapp show \
  --name k8sgpt-frontend \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn -o tsv)

echo "Frontend URL: https://$FRONTEND_URL"
```

### Step 6: Access Your Dashboard

Open your browser to `https://$FRONTEND_URL`

---

## 🔐 Security Best Practices

### 1. Service Account (Recommended)
- ✅ RBAC-controlled read-only access
- ✅ No kubeconfig files stored
- ✅ Token rotation supported
- ✅ Audit logging

### 2. Network Security
```bash
# Restrict ingress to specific IPs (optional)
az containerapp ingress access-restriction set \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --rule-name "AllowCorporateNetwork" \
  --ip-address-range "203.0.113.0/24" \
  --action Allow
```

### 3. Managed Identity (Advanced)
Use Azure Managed Identity for AKS authentication:
```bash
az containerapp identity assign \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --system-assigned
```

---

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

---

## 📊 Monitoring & Logging

### Azure Monitor Integration

```bash
# Enable Application Insights
az monitor app-insights component create \
  --app k8sgpt-insights \
  --location $LOCATION \
  --resource-group $RESOURCE_GROUP

# Get instrumentation key
INSTRUMENTATION_KEY=$(az monitor app-insights component show \
  --app k8sgpt-insights \
  --resource-group $RESOURCE_GROUP \
  --query instrumentationKey -o tsv)

# Update container apps
az containerapp update \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --set-env-vars APPLICATIONINSIGHTS_CONNECTION_STRING="InstrumentationKey=$INSTRUMENTATION_KEY"
```

---

## 🔄 CI/CD with GitHub Actions

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy to Azure Container Apps

on:
  push:
    branches: [ main ]

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Login to Azure
      uses: azure/login@v1
      with:
        creds: ${{ secrets.AZURE_CREDENTIALS }}
    
    - name: Build and push images
      run: |
        az acr build --registry ${{ secrets.ACR_NAME }} \
          --image k8sgpt-backend:${{ github.sha }} \
          --file backend/Dockerfile backend/
        
        az acr build --registry ${{ secrets.ACR_NAME }} \
          --image k8sgpt-frontend:${{ github.sha }} \
          --file frontend/Dockerfile frontend/
    
    - name: Deploy to Container Apps
      run: |
        az containerapp update \
          --name k8sgpt-backend \
          --resource-group ${{ secrets.RESOURCE_GROUP }} \
          --image ${{ secrets.ACR_NAME }}.azurecr.io/k8sgpt-backend:${{ github.sha }}
```

---

## 🛠️ Troubleshooting

### Common Issues

**1. Can't connect to Kubernetes cluster**
```bash
# Verify token is valid
kubectl auth can-i get pods --all-namespaces --token=$TOKEN

# Check cluster URL is correct
curl -k -H "Authorization: Bearer $TOKEN" https://YOUR-CLUSTER-URL/api/v1/namespaces
```

**2. OpenAI API errors**
```bash
# Test Azure OpenAI connection
curl https://YOUR-RESOURCE.openai.azure.com/openai/deployments/gpt-4/chat/completions?api-version=2024-02-15-preview \
  -H "api-key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hello"}]}'
```

**3. Container app not starting**
```bash
# Check logs
az containerapp logs show \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --tail 50
```

---

## 📚 API Documentation

Once deployed, access interactive API docs at:
- Swagger UI: `https://<backend-url>/docs`
- ReDoc: `https://<backend-url>/redoc`

---

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) first.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [K8sGPT](https://k8sgpt.ai/) - Kubernetes troubleshooting AI
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [React](https://react.dev/) - UI library
- [Azure Container Apps](https://azure.microsoft.com/products/container-apps/) - Hosting platform

---

## 📞 Support

- 📧 Email: support@k8sgpt-dashboard.com
- 💬 Discord: [Join our community](https://discord.gg/k8sgpt)
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/k8sgpt-webui/issues)

---

**Built with ❤️ for the Kubernetes community**
