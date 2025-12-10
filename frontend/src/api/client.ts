import axios, { AxiosInstance } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  // Health check
  async healthCheck() {
    const response = await this.client.get('/health');
    return response.data;
  }

  // Cluster Management
  async connectCluster(config: {
    cluster_url: string;
    cluster_name: string;
    service_account_token?: string;
    kubeconfig_content?: string;
  }) {
    const response = await this.client.post('/api/cluster/connect', config);
    return response.data;
  }

  async getClusterStatus() {
    const response = await this.client.get('/api/cluster/status');
    return response.data;
  }

  async deployAgent() {
    const response = await this.client.post('/api/cluster/deploy-agent');
    return response.data;
  }

  // Dashboard
  async getDashboardOverview() {
    const response = await this.client.get('/api/dashboard/overview');
    return response.data;
  }

  // Scan
  async runScan(params?: { namespaces?: string[]; filters?: string[] }) {
    const response = await this.client.post('/api/scan/run', params);
    return response.data;
  }

  async getScanResults(params?: { limit?: number; namespace?: string }) {
    const response = await this.client.get('/api/scan/results', { params });
    return response.data;
  }

  async getScanById(scanId: string) {
    const response = await this.client.get(`/api/scan/results/${scanId}`);
    return response.data;
  }

  // Issues
  async getIssueInsights(issueId: string) {
    const response = await this.client.get(`/api/issues/${issueId}/insights`);
    return response.data;
  }

  // Timeline
  async getTimeline(params?: {
    start_date?: string;
    end_date?: string;
    limit?: number;
  }) {
    const response = await this.client.get('/api/history/timeline', { params });
    return response.data;
  }

  async getIncidents(status?: string) {
    const response = await this.client.get('/api/history/incidents', {
      params: { status },
    });
    return response.data;
  }

  // Remediation
  async applyRemediation(issueId: string, action: string) {
    const response = await this.client.post('/api/remediation/apply', {
      issue_id: issueId,
      action,
    });
    return response.data;
  }

  async getRemediationSuggestions() {
    const response = await this.client.get('/api/remediation/suggestions');
    return response.data;
  }

  // Graph
  async getClusterGraph(namespace?: string) {
    const response = await this.client.get('/api/graph/cluster', {
      params: { namespace },
    });
    return response.data;
  }

  // Chat
  async sendChatMessage(message: string, conversationId?: string) {
    const response = await this.client.post('/api/chat/message', {
      message,
      conversation_id: conversationId,
    });
    return response.data;
  }

  // WebSocket for chat
  createChatWebSocket(): WebSocket {
    const wsUrl = API_BASE_URL.replace('http', 'ws') + '/ws/chat';
    return new WebSocket(wsUrl);
  }
}

export const apiClient = new ApiClient();
export default apiClient;
