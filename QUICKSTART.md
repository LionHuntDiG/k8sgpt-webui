# 🚀 Quick Start Guide - K8sGPT Web Dashboard

## Get Started in 5 Minutes!

### Prerequisites Check
```bash
# Verify installations
az --version          # Azure CLI
kubectl version       # Kubernetes CLI
docker --version      # Docker
node --version        # Node.js (v18+)
python --version      # Python (3.11+)
```

## Option 1: Local Development (Fastest)

### Step 1: Clone and Setup

```bash
# Clone repository
cd /Users/cool/k8sgpt-webui/k8sgpt-webui

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env

# Edit .env and add:
# - Your K8s cluster URL
# - OpenAI or Azure OpenAI key
nano .env

# Frontend setup
cd ../frontend
npm install
```

### Step 2: Run Locally

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

**Access:** http://localhost:3000

---

## Option 2: Docker Compose (Easiest)

```bash
# Edit environment variables
cp backend/.env.example backend/.env
# Add your K8s and OpenAI credentials

# Start everything
docker-compose up --build

# Access
# Frontend: http://localhost
# Backend: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

---

## Option 3: Azure Container Apps (Production)

### Automated Deployment

```bash
# Make script executable (already done!)
# ./deploy.sh

# Run deployment script
./deploy.sh

# Follow the interactive prompts
```

### Manual Deployment

```bash
# 1. Set variables
RESOURCE_GROUP="k8sgpt-rg"
LOCATION="eastus"
ACR_NAME="yourregistryname"  # Must be globally unique

# 2. Create Azure resources
az group create --name $RESOURCE_GROUP --location $LOCATION

az acr create \
  --resource-group $RESOURCE_GROUP \
  --name $ACR_NAME \
  --sku Basic

az containerapp env create \
  --name k8sgpt-env \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION

# 3. Build and push images
az acr login --name $ACR_NAME

docker build -t $ACR_NAME.azurecr.io/k8sgpt-backend:latest ./backend
docker push $ACR_NAME.azurecr.io/k8sgpt-backend:latest

docker build -t $ACR_NAME.azurecr.io/k8sgpt-frontend:latest ./frontend
docker push $ACR_NAME.azurecr.io/k8sgpt-frontend:latest

# 4. Get K8s service account token
kubectl create namespace k8sgpt-webui
kubectl apply -f azure-containerapp.yaml
TOKEN=$(kubectl create token k8sgpt-sa -n k8sgpt-webui --duration=8760h)

# 5. Deploy backend
az containerapp create \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --environment k8sgpt-env \
  --image $ACR_NAME.azurecr.io/k8sgpt-backend:latest \
  --target-port 8000 \
  --ingress external \
  --secrets k8s-token="$TOKEN" azure-openai-key="YOUR_KEY" \
  --env-vars K8S_CLUSTER_URL="YOUR_CLUSTER" \
             K8S_SERVICE_ACCOUNT_TOKEN=secretref:k8s-token \
             AZURE_OPENAI_KEY=secretref:azure-openai-key \
  --cpu 0.5 --memory 1.0Gi

# 6. Get backend URL
BACKEND_URL=$(az containerapp show \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn -o tsv)

# 7. Deploy frontend
az containerapp create \
  --name k8sgpt-frontend \
  --resource-group $RESOURCE_GROUP \
  --environment k8sgpt-env \
  --image $ACR_NAME.azurecr.io/k8sgpt-frontend:latest \
  --target-port 80 \
  --ingress external \
  --env-vars VITE_API_URL="https://$BACKEND_URL" \
  --cpu 0.25 --memory 0.5Gi

# 8. Get frontend URL
FRONTEND_URL=$(az containerapp show \
  --name k8sgpt-frontend \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn -o tsv)

echo "🎉 Deployment complete!"
echo "Frontend: https://$FRONTEND_URL"
echo "Backend: https://$BACKEND_URL"
```

---

## First Time Setup

### 1. Configure K8s Connection

**Option A: Service Account Token (Recommended for Production)**

```bash
# Get your K8s cluster URL
kubectl cluster-info

# Create service account
kubectl create serviceaccount k8sgpt-sa -n k8sgpt-webui
kubectl create clusterrolebinding k8sgpt-reader \
  --clusterrole=view \
  --serviceaccount=k8sgpt-webui:k8sgpt-sa

# Get token
TOKEN=$(kubectl create token k8sgpt-sa -n k8sgpt-webui --duration=8760h)
echo $TOKEN
```

Add to `.env`:
```bash
K8S_CLUSTER_URL=https://your-cluster.region.azmk8s.io:443
K8S_SERVICE_ACCOUNT_TOKEN=<your-token>
```

**Option B: Kubeconfig (Development Only)**

```bash
# Copy your kubeconfig
cat ~/.kube/config
```

Add to `.env`:
```bash
# Leave K8S_SERVICE_ACCOUNT_TOKEN empty
# App will use kubeconfig from ~/.kube/config
```

### 2. Configure AI Backend

**Option A: Azure OpenAI (Recommended)**

```bash
# Get from Azure Portal
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_KEY=your-key
AZURE_OPENAI_DEPLOYMENT=gpt-4
```

**Option B: OpenAI**

```bash
OPENAI_API_KEY=sk-your-key
```

### 3. Test Connection

```bash
# Test backend
curl http://localhost:8000/health

# Test K8s connection
curl http://localhost:8000/api/cluster/status

# Test scan
curl -X POST http://localhost:8000/api/scan/run
```

---

## Using the Dashboard

### 1. **Dashboard** - Cluster Overview
- View node health
- See pod status
- Monitor issues by severity

### 2. **Run a Scan**
```
Navigate to: Scan Results → Click "Run New Scan"
```

### 3. **Chat with Cluster Doctor**
```
Navigate to: Cluster Doctor
Ask: "Why is my payment service slow?"
```

### 4. **View Issue Details**
```
Click any issue → See AI-powered insights
- What happened
- Root cause
- Suggested fix
- Impact analysis
```

### 5. **Apply Remediation**
```
Navigate to: Remediation Center
Select issue → Choose action:
- Apply fix via kubectl
- Create GitHub PR
- Download YAML
```

---

## Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version  # Should be 3.11+

# Check if port is in use
lsof -i :8000

# Check logs
cd backend
python main.py  # See detailed errors
```

### Frontend won't start
```bash
# Check Node version
node --version  # Should be 18+

# Clear cache
rm -rf node_modules package-lock.json
npm install

# Check port
lsof -i :3000
```

### Can't connect to Kubernetes
```bash
# Test kubectl connectivity
kubectl get nodes

# Verify token
kubectl auth can-i get pods --all-namespaces --token=$TOKEN

# Check cluster URL
curl -k -H "Authorization: Bearer $TOKEN" \
  https://your-cluster-url/api/v1/namespaces
```

### OpenAI errors
```bash
# Test Azure OpenAI
curl https://your-resource.openai.azure.com/openai/deployments/gpt-4/chat/completions?api-version=2024-02-15-preview \
  -H "api-key: $AZURE_OPENAI_KEY" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"test"}]}'
```

---

## Next Steps

1. ✅ **Explore the Dashboard** - Familiarize yourself with all pages
2. 🔍 **Run Your First Scan** - Identify issues in your cluster
3. 💬 **Try the Chat** - Ask natural language questions
4. 🔧 **Apply a Fix** - Use automated remediation
5. 📊 **Check Timeline** - Review historical incidents
6. 🌐 **Deploy to Azure** - Move to production

---

## Common Use Cases

### Use Case 1: On-Call Troubleshooting
```
1. Get alert: "Payment service down"
2. Open Chat → Ask: "What's wrong with payment service?"
3. AI shows: CrashLoopBackOff, CPU throttling
4. Apply fix: Increase CPU limits
5. Monitor: Check Dashboard for recovery
```

### Use Case 2: Cluster Health Check
```
1. Open Dashboard
2. Review failed pods
3. Check namespace health
4. Run full cluster scan
5. Review AI insights for critical issues
```

### Use Case 3: Incident Review
```
1. Navigate to Timeline
2. Filter by date/severity
3. Review what happened
4. Check resolutions
5. Document learnings
```

---

## Getting Help

- 📖 **Documentation**: See [README.md](README.md) and [ARCHITECTURE.md](ARCHITECTURE.md)
- 🐛 **Issues**: Report bugs on GitHub
- 💬 **Community**: Join our Discord
- 📧 **Support**: Email support@k8sgpt-dashboard.com

---

**Built with ❤️ for SREs and DevOps Engineers**
