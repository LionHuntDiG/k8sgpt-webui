# Backend Dockerfile for Azure Container Apps

FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install k8sgpt CLI (optional, for direct integration)
RUN curl -LO "https://github.com/k8sgpt-ai/k8sgpt/releases/latest/download/k8sgpt_$(uname -s)_$(uname -m).tar.gz" \
    && tar -xvf k8sgpt_*.tar.gz \
    && mv k8sgpt /usr/local/bin/ \
    && rm k8sgpt_*.tar.gz

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
