#!/bin/bash

# K8sGPT Web Dashboard - Azure Deployment Script
# This script automates the deployment to Azure Container Apps

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}╔════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  K8sGPT Dashboard - Azure Deployment      ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════╝${NC}"
echo ""

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

if ! command -v az &> /dev/null; then
    echo -e "${RED}❌ Azure CLI not found. Please install: https://aka.ms/azure-cli${NC}"
    exit 1
fi

if ! command -v kubectl &> /dev/null; then
    echo -e "${RED}❌ kubectl not found. Please install: https://kubernetes.io/docs/tasks/tools/${NC}"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker not found. Please install: https://docs.docker.com/get-docker/${NC}"
    exit 1
fi

echo -e "${GREEN}✓ All prerequisites met${NC}"
echo ""

# Prompt for configuration
read -p "Azure Resource Group name (default: k8sgpt-rg): " RESOURCE_GROUP
RESOURCE_GROUP=${RESOURCE_GROUP:-k8sgpt-rg}

read -p "Azure Location (default: eastus): " LOCATION
LOCATION=${LOCATION:-eastus}

read -p "Azure Container Registry name (must be globally unique): " ACR_NAME
if [ -z "$ACR_NAME" ]; then
    echo -e "${RED}❌ ACR name is required${NC}"
    exit 1
fi

read -p "Kubernetes Cluster URL: " K8S_CLUSTER_URL
if [ -z "$K8S_CLUSTER_URL" ]; then
    echo -e "${RED}❌ Kubernetes cluster URL is required${NC}"
    exit 1
fi

read -p "Azure OpenAI Endpoint: " AZURE_OPENAI_ENDPOINT
read -sp "Azure OpenAI API Key: " AZURE_OPENAI_KEY
echo ""

# Confirm
echo ""
echo -e "${YELLOW}Configuration:${NC}"
echo "  Resource Group: $RESOURCE_GROUP"
echo "  Location: $LOCATION"
echo "  ACR Name: $ACR_NAME"
echo "  K8s Cluster: $K8S_CLUSTER_URL"
echo ""
read -p "Proceed with deployment? (y/N): " CONFIRM
if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled."
    exit 0
fi

echo ""
echo -e "${GREEN}Starting deployment...${NC}"
echo ""

# Step 1: Create resource group
echo -e "${YELLOW}[1/8] Creating resource group...${NC}"
az group create --name $RESOURCE_GROUP --location $LOCATION --output none
echo -e "${GREEN}✓ Resource group created${NC}"

# Step 2: Create ACR
echo -e "${YELLOW}[2/8] Creating Azure Container Registry...${NC}"
az acr create --resource-group $RESOURCE_GROUP \
  --name $ACR_NAME --sku Basic --output none
echo -e "${GREEN}✓ ACR created${NC}"

# Step 3: Create Container Apps environment
echo -e "${YELLOW}[3/8] Creating Container Apps environment...${NC}"
CONTAINER_APP_ENV="k8sgpt-env"
az containerapp env create \
  --name $CONTAINER_APP_ENV \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION \
  --output none
echo -e "${GREEN}✓ Container Apps environment created${NC}"

# Step 4: Build and push images
echo -e "${YELLOW}[4/8] Building and pushing Docker images...${NC}"
az acr login --name $ACR_NAME

echo "  Building backend..."
docker build -t $ACR_NAME.azurecr.io/k8sgpt-backend:latest ./backend
docker push $ACR_NAME.azurecr.io/k8sgpt-backend:latest

echo "  Building frontend..."
docker build -t $ACR_NAME.azurecr.io/k8sgpt-frontend:latest ./frontend
docker push $ACR_NAME.azurecr.io/k8sgpt-frontend:latest

echo -e "${GREEN}✓ Images pushed to ACR${NC}"

# Step 5: Deploy Kubernetes resources and get token
echo -e "${YELLOW}[5/8] Deploying Kubernetes service account...${NC}"
kubectl create namespace k8sgpt-webui --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f azure-containerapp.yaml

# Wait for service account to be created
sleep 5

# Get service account token
SECRET_NAME=$(kubectl get serviceaccount k8sgpt-sa -n k8sgpt-webui -o jsonpath='{.secrets[0].name}' 2>/dev/null || echo "")

if [ -z "$SECRET_NAME" ]; then
    # Kubernetes 1.24+ - create token manually
    kubectl create token k8sgpt-sa -n k8sgpt-webui --duration=8760h > /tmp/k8s-token
    TOKEN=$(cat /tmp/k8s-token)
    rm /tmp/k8s-token
else
    TOKEN=$(kubectl get secret $SECRET_NAME -n k8sgpt-webui -o jsonpath='{.data.token}' | base64 --decode)
fi

echo -e "${GREEN}✓ Service account configured${NC}"

# Step 6: Deploy backend
echo -e "${YELLOW}[6/8] Deploying backend Container App...${NC}"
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
    azure-openai-key="$AZURE_OPENAI_KEY" \
    azure-openai-endpoint="$AZURE_OPENAI_ENDPOINT" \
  --env-vars \
    K8S_CLUSTER_URL="$K8S_CLUSTER_URL" \
    K8S_SERVICE_ACCOUNT_TOKEN=secretref:k8s-token \
    AZURE_OPENAI_KEY=secretref:azure-openai-key \
    AZURE_OPENAI_ENDPOINT=secretref:azure-openai-endpoint \
    AZURE_OPENAI_DEPLOYMENT="gpt-4" \
    ENV="production" \
  --cpu 0.5 --memory 1.0Gi \
  --min-replicas 1 --max-replicas 5 \
  --output none

BACKEND_URL=$(az containerapp show \
  --name k8sgpt-backend \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn -o tsv)

echo -e "${GREEN}✓ Backend deployed: https://$BACKEND_URL${NC}"

# Step 7: Deploy frontend
echo -e "${YELLOW}[7/8] Deploying frontend Container App...${NC}"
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
  --min-replicas 1 --max-replicas 3 \
  --output none

FRONTEND_URL=$(az containerapp show \
  --name k8sgpt-frontend \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn -o tsv)

echo -e "${GREEN}✓ Frontend deployed: https://$FRONTEND_URL${NC}"

# Step 8: Health check
echo -e "${YELLOW}[8/8] Verifying deployment...${NC}"
sleep 10

if curl -s -o /dev/null -w "%{http_code}" https://$BACKEND_URL/health | grep -q "200"; then
    echo -e "${GREEN}✓ Backend health check passed${NC}"
else
    echo -e "${YELLOW}⚠ Backend health check failed (may take a few minutes to start)${NC}"
fi

echo ""
echo -e "${GREEN}╔════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║      Deployment Successful! 🎉             ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${GREEN}Access your dashboard at:${NC}"
echo -e "  🌐 Frontend: ${GREEN}https://$FRONTEND_URL${NC}"
echo -e "  🔧 Backend API: ${GREEN}https://$BACKEND_URL${NC}"
echo -e "  📚 API Docs: ${GREEN}https://$BACKEND_URL/docs${NC}"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "  1. Open https://$FRONTEND_URL in your browser"
echo "  2. Configure cluster connection in Settings"
echo "  3. Run your first K8sGPT scan"
echo ""
echo -e "${YELLOW}To update the deployment:${NC}"
echo "  ./deploy.sh --update"
echo ""
echo -e "${YELLOW}To view logs:${NC}"
echo "  az containerapp logs show --name k8sgpt-backend --resource-group $RESOURCE_GROUP --tail 50"
echo ""
