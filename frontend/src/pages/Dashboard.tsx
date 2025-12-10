import React from 'react';
import { useQuery } from '@tanstack/react-query';
import apiClient from '../api/client';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle,
  Server,
  Box,
  RefreshCw,
} from 'lucide-react';

export default function Dashboard() {
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => apiClient.getDashboardOverview(),
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
      </div>
    );
  }

  const overview = data?.cluster || {};
  const issues = data?.issues || {};

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900">Cluster Overview</h1>
        <button
          onClick={() => refetch()}
          className="flex items-center px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
        >
          <RefreshCw className="w-4 h-4 mr-2" />
          Refresh
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4">
        {/* Node Health */}
        <div className="p-6 bg-white rounded-lg shadow">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Nodes</p>
              <p className="mt-2 text-3xl font-bold text-gray-900">
                {overview.nodes?.ready || 0}/{overview.nodes?.total || 0}
              </p>
            </div>
            <Server className="w-12 h-12 text-blue-500" />
          </div>
          <div className="mt-4">
            <span className="text-sm text-gray-500">
              {overview.nodes?.ready} Ready
            </span>
          </div>
        </div>

        {/* Pod Health */}
        <div className="p-6 bg-white rounded-lg shadow">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Pods</p>
              <p className="mt-2 text-3xl font-bold text-gray-900">
                {overview.pods?.running || 0}/{overview.pods?.total || 0}
              </p>
            </div>
            <Box className="w-12 h-12 text-green-500" />
          </div>
          <div className="mt-4 space-y-1">
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Running</span>
              <span className="font-medium">{overview.pods?.running || 0}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Failed</span>
              <span className="font-medium text-red-600">
                {overview.pods?.failed || 0}
              </span>
            </div>
          </div>
        </div>

        {/* Critical Issues */}
        <div className="p-6 bg-white rounded-lg shadow">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">
                Critical Issues
              </p>
              <p className="mt-2 text-3xl font-bold text-red-600">
                {issues.by_severity?.critical || 0}
              </p>
            </div>
            <AlertCircle className="w-12 h-12 text-red-500" />
          </div>
          <div className="mt-4">
            <span className="text-sm text-gray-500">Requires immediate attention</span>
          </div>
        </div>

        {/* Total Issues */}
        <div className="p-6 bg-white rounded-lg shadow">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Total Issues</p>
              <p className="mt-2 text-3xl font-bold text-orange-600">
                {issues.total || 0}
              </p>
            </div>
            <AlertTriangle className="w-12 h-12 text-orange-500" />
          </div>
          <div className="mt-4 flex gap-4">
            <span className="text-sm text-gray-500">
              High: {issues.by_severity?.high || 0}
            </span>
            <span className="text-sm text-gray-500">
              Medium: {issues.by_severity?.medium || 0}
            </span>
          </div>
        </div>
      </div>

      {/* Failed Pods */}
      {overview.failed_pods && overview.failed_pods.length > 0 && (
        <div className="p-6 bg-white rounded-lg shadow">
          <h2 className="mb-4 text-xl font-bold text-gray-900">
            Failed Pods
          </h2>
          <div className="space-y-3">
            {overview.failed_pods.map((pod: any, index: number) => (
              <div
                key={index}
                className="flex items-center justify-between p-4 border border-red-200 rounded-lg bg-red-50"
              >
                <div className="flex items-center space-x-4">
                  <AlertCircle className="w-5 h-5 text-red-600" />
                  <div>
                    <p className="font-medium text-gray-900">{pod.name}</p>
                    <p className="text-sm text-gray-600">
                      {pod.namespace} • {pod.status}
                    </p>
                  </div>
                </div>
                <div className="text-sm text-gray-600">{pod.reason}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Namespace Health */}
      <div className="p-6 bg-white rounded-lg shadow">
        <h2 className="mb-4 text-xl font-bold text-gray-900">
          Namespace Health
        </h2>
        <div className="space-y-3">
          {overview.namespaces?.map((ns: any, index: number) => (
            <div
              key={index}
              className="flex items-center justify-between p-4 border rounded-lg"
            >
              <div>
                <p className="font-medium text-gray-900">{ns.name}</p>
                <p className="text-sm text-gray-600">
                  {ns.pod_count} pods
                </p>
              </div>
              <div className="flex items-center gap-4">
                <div className="flex items-center">
                  <CheckCircle className="w-4 h-4 mr-1 text-green-500" />
                  <span className="text-sm font-medium">{ns.healthy}</span>
                </div>
                {ns.unhealthy > 0 && (
                  <div className="flex items-center">
                    <AlertCircle className="w-4 h-4 mr-1 text-red-500" />
                    <span className="text-sm font-medium text-red-600">
                      {ns.unhealthy}
                    </span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Top Issues by Category */}
      <div className="p-6 bg-white rounded-lg shadow">
        <h2 className="mb-4 text-xl font-bold text-gray-900">
          Issues by Category
        </h2>
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          {Object.entries(issues.by_category || {}).map(([category, count]) => (
            <div key={category} className="p-4 border rounded-lg">
              <p className="text-sm text-gray-600">{category}</p>
              <p className="mt-1 text-2xl font-bold text-gray-900">{count as number}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
