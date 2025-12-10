#!/bin/bash

# K8sGPT Web Dashboard - System Verification Script
# Checks all prerequisites and configurations before deployment

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════════════╗"
echo "║     K8sGPT Dashboard - System Verification            ║"
echo "║     Checking prerequisites and configuration...        ║"
echo "╚════════════════════════════════════════════════════════╝"
echo -e "${NC}"
echo ""

ERRORS=0
WARNINGS=0

# Function to check command
check_command() {
    if command -v $1 &> /dev/null; then
        echo -e "${GREEN}✓${NC} $1 is installed"
        if [ ! -z "$2" ]; then
            VERSION=$($1 $2 2>&1 | head -n1)
            echo -e "  ${BLUE}→${NC} $VERSION"
        fi
    else
        echo -e "${RED}✗${NC} $1 is NOT installed"
        echo -e "  ${YELLOW}→${NC} Install from: $3"
        ((ERRORS++))
    fi
}

# Function to check file
check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} $1 exists"
    else
        echo -e "${YELLOW}⚠${NC} $1 missing"
        echo -e "  ${YELLOW}→${NC} $2"
        ((WARNINGS++))
    fi
}

# Check prerequisites
echo -e "${BLUE}[1/5] Checking System Prerequisites${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
check_command "python" "--version" "https://python.org"
check_command "node" "--version" "https://nodejs.org"
check_command "npm" "--version" "https://nodejs.org"
check_command "docker" "--version" "https://docs.docker.com/get-docker/"
check_command "kubectl" "version --client" "https://kubernetes.io/docs/tasks/tools/"
check_command "az" "--version" "https://aka.ms/azure-cli"
check_command "git" "--version" "https://git-scm.com"
echo ""

# Check Python version
echo -e "${BLUE}[2/5] Checking Python Environment${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
PYTHON_VERSION=$(python --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 11 ]; then
    echo -e "${GREEN}✓${NC} Python version $PYTHON_VERSION (>= 3.11 required)"
else
    echo -e "${RED}✗${NC} Python version $PYTHON_VERSION (< 3.11)"
    echo -e "  ${YELLOW}→${NC} Please upgrade to Python 3.11 or higher"
    ((ERRORS++))
fi

# Check if venv exists
if [ -d "backend/venv" ]; then
    echo -e "${GREEN}✓${NC} Python virtual environment exists"
else
    echo -e "${YELLOW}⚠${NC} Python virtual environment not found"
    echo -e "  ${YELLOW}→${NC} Run: cd backend && python -m venv venv"
    ((WARNINGS++))
fi
echo ""

# Check Node version
echo -e "${BLUE}[3/5] Checking Node.js Environment${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
NODE_VERSION=$(node --version | sed 's/v//')
NODE_MAJOR=$(echo $NODE_VERSION | cut -d. -f1)

if [ "$NODE_MAJOR" -ge 18 ]; then
    echo -e "${GREEN}✓${NC} Node.js version $NODE_VERSION (>= 18 required)"
else
    echo -e "${RED}✗${NC} Node.js version $NODE_VERSION (< 18)"
    echo -e "  ${YELLOW}→${NC} Please upgrade to Node.js 18 or higher"
    ((ERRORS++))
fi

# Check if node_modules exists
if [ -d "frontend/node_modules" ]; then
    echo -e "${GREEN}✓${NC} Node modules installed"
else
    echo -e "${YELLOW}⚠${NC} Node modules not installed"
    echo -e "  ${YELLOW}→${NC} Run: cd frontend && npm install"
    ((WARNINGS++))
fi
echo ""

# Check configuration files
echo -e "${BLUE}[4/5] Checking Configuration Files${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
check_file "backend/.env" "Copy from backend/.env.example and configure"
check_file "backend/requirements.txt" "Should exist - this is critical!"
check_file "frontend/package.json" "Should exist - this is critical!"
check_file "docker-compose.yml" "Should exist for local development"
check_file "azure-containerapp.yaml" "Should exist for Azure deployment"
check_file "deploy.sh" "Should exist for automated deployment"
echo ""

# Check environment variables
echo -e "${BLUE}[5/5] Checking Environment Configuration${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -f "backend/.env" ]; then
    # Check for critical env vars
    if grep -q "K8S_CLUSTER_URL" backend/.env && ! grep -q "K8S_CLUSTER_URL=$" backend/.env; then
        echo -e "${GREEN}✓${NC} K8S_CLUSTER_URL configured"
    else
        echo -e "${YELLOW}⚠${NC} K8S_CLUSTER_URL not configured"
        ((WARNINGS++))
    fi

    if grep -q "OPENAI_API_KEY" backend/.env && ! grep -q "OPENAI_API_KEY=$" backend/.env; then
        echo -e "${GREEN}✓${NC} OPENAI_API_KEY configured"
    elif grep -q "AZURE_OPENAI_KEY" backend/.env && ! grep -q "AZURE_OPENAI_KEY=$" backend/.env; then
        echo -e "${GREEN}✓${NC} AZURE_OPENAI_KEY configured"
    else
        echo -e "${YELLOW}⚠${NC} No AI API key configured (OpenAI or Azure OpenAI)"
        echo -e "  ${YELLOW}→${NC} Configure OPENAI_API_KEY or AZURE_OPENAI_KEY in backend/.env"
        ((WARNINGS++))
    fi
else
    echo -e "${YELLOW}⚠${NC} backend/.env not found"
    echo -e "  ${YELLOW}→${NC} Copy backend/.env.example to backend/.env and configure"
    ((WARNINGS++))
fi
echo ""

# Test Kubernetes connection
echo -e "${BLUE}[Bonus] Testing Kubernetes Connection${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if kubectl cluster-info &> /dev/null; then
    echo -e "${GREEN}✓${NC} kubectl can connect to cluster"
    kubectl cluster-info | head -n2 | sed 's/^/  /'
else
    echo -e "${YELLOW}⚠${NC} kubectl cannot connect to cluster"
    echo -e "  ${YELLOW}→${NC} Configure kubectl: kubectl config use-context <your-context>"
    ((WARNINGS++))
fi
echo ""

# Summary
echo -e "${BLUE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║                   VERIFICATION SUMMARY                  ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════╝${NC}"
echo ""

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}🎉 Perfect! All checks passed!${NC}"
    echo ""
    echo -e "${GREEN}You're ready to:${NC}"
    echo -e "  1️⃣  Start local development:"
    echo -e "     ${BLUE}docker-compose up${NC}"
    echo ""
    echo -e "  2️⃣  Deploy to Azure:"
    echo -e "     ${BLUE}./deploy.sh${NC}"
    echo ""
elif [ $ERRORS -eq 0 ]; then
    echo -e "${YELLOW}⚠  $WARNINGS Warning(s) found${NC}"
    echo ""
    echo -e "${YELLOW}You can proceed, but some features may not work.${NC}"
    echo -e "Review the warnings above and fix them for full functionality."
    echo ""
elif [ $ERRORS -gt 0 ]; then
    echo -e "${RED}✗ $ERRORS Error(s) found${NC}"
    if [ $WARNINGS -gt 0 ]; then
        echo -e "${YELLOW}⚠  $WARNINGS Warning(s) found${NC}"
    fi
    echo ""
    echo -e "${RED}Please fix the errors above before proceeding.${NC}"
    echo ""
    exit 1
fi

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Next Steps:${NC}"
echo ""
echo -e "📖 Read the docs:"
echo -e "   • ${BLUE}README.md${NC} - Complete setup guide"
echo -e "   • ${BLUE}QUICKSTART.md${NC} - Get started in 5 minutes"
echo -e "   • ${BLUE}ARCHITECTURE.md${NC} - System architecture"
echo ""
echo -e "🚀 Start developing:"
echo -e "   • Local: ${BLUE}docker-compose up${NC}"
echo -e "   • Backend: ${BLUE}cd backend && uvicorn main:app --reload${NC}"
echo -e "   • Frontend: ${BLUE}cd frontend && npm run dev${NC}"
echo ""
echo -e "☁️  Deploy to Azure:"
echo -e "   • Automated: ${BLUE}./deploy.sh${NC}"
echo -e "   • Manual: See ${BLUE}README.md${NC} Azure section"
echo ""
echo -e "${GREEN}Happy troubleshooting! 🔍${NC}"
