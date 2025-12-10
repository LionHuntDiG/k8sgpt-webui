import React from 'react';
import { Outlet, NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Search,
  Clock,
  Wrench,
  MessageSquare,
  Network,
  Settings as SettingsIcon,
  Activity,
} from 'lucide-react';

const navigation = [
  { name: 'Dashboard', to: '/dashboard', icon: LayoutDashboard },
  { name: 'Scan Results', to: '/scan', icon: Search },
  { name: 'Timeline', to: '/timeline', icon: Clock },
  { name: 'Remediation', to: '/remediation', icon: Wrench },
  { name: 'Cluster Doctor', to: '/chat', icon: MessageSquare },
  { name: 'Cluster Graph', to: '/graph', icon: Network },
  { name: 'Settings', to: '/settings', icon: SettingsIcon },
];

export default function Layout() {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Sidebar */}
      <div className="fixed inset-y-0 left-0 w-64 bg-gray-900">
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center h-16 px-6 bg-gray-800">
            <Activity className="w-8 h-8 text-blue-400" />
            <span className="ml-3 text-xl font-bold text-white">
              K8sGPT Dashboard
            </span>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
            {navigation.map((item) => (
              <NavLink
                key={item.name}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center px-3 py-2 text-sm font-medium rounded-lg transition-colors ${
                    isActive
                      ? 'bg-gray-800 text-white'
                      : 'text-gray-300 hover:bg-gray-800 hover:text-white'
                  }`
                }
              >
                <item.icon className="w-5 h-5 mr-3" />
                {item.name}
              </NavLink>
            ))}
          </nav>

          {/* Footer */}
          <div className="p-4 border-t border-gray-800">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>v1.0.0</span>
              <span className="flex items-center">
                <div className="w-2 h-2 mr-2 bg-green-400 rounded-full animate-pulse" />
                Connected
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="pl-64">
        <main className="p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
