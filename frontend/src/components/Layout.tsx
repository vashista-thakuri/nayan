import { useState, useEffect } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { LayoutDashboard, MessageSquare, Database, Wrench, Settings, CircleDot } from 'lucide-react';
import { getHealth } from '../api/health';

const NAV_ITEMS = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/chat', icon: MessageSquare, label: 'Chat' },
  { to: '/memory', icon: Database, label: 'Memory' },
  { to: '/tools', icon: Wrench, label: 'Tools' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

export function Layout() {
  const [isHealthy, setIsHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const data = await getHealth();
        setIsHealthy(data.status === 'ok');
      } catch {
        setIsHealthy(false);
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="flex h-screen flex-col bg-surface-0">
      {/* Top navigation bar */}
      <header className="flex items-center justify-between px-6 py-3 border-b border-border">
        <div className="flex items-center gap-6">
          {/* Logo */}
          <NavLink to="/" className="flex items-center gap-2 group">
            <div className="h-7 w-7 rounded-md bg-white flex items-center justify-center">
              <span className="text-black text-xs font-semibold">N</span>
            </div>
            <span className="text-sm font-medium text-text-primary group-hover:text-white transition-colors">
              nayan
            </span>
          </NavLink>

          {/* Nav links */}
          <nav className="flex items-center gap-1">
            {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-1.5 rounded-md text-sm transition-colors duration-100 ${
                    isActive
                      ? 'bg-surface-3 text-text-primary'
                      : 'text-text-secondary hover:text-text-primary hover:bg-surface-2'
                  }`
                }
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </NavLink>
            ))}
          </nav>
        </div>

        {/* Status indicator */}
        <div className="flex items-center gap-2 text-xs text-text-tertiary">
          <CircleDot
            className={`h-3 w-3 ${
              isHealthy === null
                ? 'text-text-tertiary'
                : isHealthy
                ? 'text-success'
                : 'text-danger'
            }`}
          />
          <span className="hidden sm:inline">
            {isHealthy === null ? 'Connecting...' : isHealthy ? 'Connected' : 'Offline'}
          </span>
        </div>
      </header>

      {/* Page content */}
      <main className="flex-1 overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
}
