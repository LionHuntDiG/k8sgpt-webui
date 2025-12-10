import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import ScanResults from './pages/ScanResults';
import IssueDetails from './pages/IssueDetails';
import Timeline from './pages/Timeline';
import Remediation from './pages/Remediation';
import Chat from './pages/Chat';
import ClusterGraph from './pages/ClusterGraph';
import Settings from './pages/Settings';
import './App.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="scan" element={<ScanResults />} />
            <Route path="issues/:issueId" element={<IssueDetails />} />
            <Route path="timeline" element={<Timeline />} />
            <Route path="remediation" element={<Remediation />} />
            <Route path="chat" element={<Chat />} />
            <Route path="graph" element={<ClusterGraph />} />
            <Route path="settings" element={<Settings />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
