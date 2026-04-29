import { useState, useEffect } from 'react';
import {
  Brain, FileText, MessagesSquare, Wrench, StickyNote,
  Cpu, Wifi, Activity,
} from 'lucide-react';
import { getDashboardStats, type DashboardStats } from '../api/dashboard';

interface Widget {
  id: string;
  label: string;
  icon: typeof Brain;
  getValue: (stats: DashboardStats) => string | number;
  color: string;
}

const WIDGETS: Widget[] = [
  { id: 'memories', label: 'Memories', icon: Brain, getValue: s => s.memories, color: 'text-purple-400' },
  { id: 'documents', label: 'Documents', icon: FileText, getValue: s => s.documents, color: 'text-blue-400' },
  { id: 'sessions', label: 'Sessions', icon: MessagesSquare, getValue: s => s.sessions, color: 'text-green-400' },
  { id: 'tools', label: 'Tools', icon: Wrench, getValue: s => s.tools_registered, color: 'text-orange-400' },
  { id: 'executions', label: 'Tool Calls', icon: Activity, getValue: s => s.tool_executions, color: 'text-cyan-400' },
  { id: 'notes', label: 'Notes', icon: StickyNote, getValue: s => s.notes, color: 'text-yellow-400' },
  { id: 'model', label: 'Model', icon: Cpu, getValue: s => s.model, color: 'text-pink-400' },
  { id: 'iot', label: 'IoT', icon: Wifi, getValue: s => s.iot_provider, color: 'text-teal-400' },
];

export function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [visibleWidgets, setVisibleWidgets] = useState<string[]>(() => {
    const saved = localStorage.getItem('nayan_dashboard_widgets');
    return saved ? JSON.parse(saved) : WIDGETS.map(w => w.id);
  });

  useEffect(() => {
    loadStats();
    const interval = setInterval(loadStats, 30000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    localStorage.setItem('nayan_dashboard_widgets', JSON.stringify(visibleWidgets));
  }, [visibleWidgets]);

  async function loadStats() {
    try {
      const data = await getDashboardStats();
      setStats(data);
    } catch {
      // Silently fail — will show loading state
    } finally {
      setLoading(false);
    }
  }

  const toggleWidget = (id: string) => {
    setVisibleWidgets(prev =>
      prev.includes(id) ? prev.filter(w => w !== id) : [...prev, id]
    );
  };

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-text-primary">Dashboard</h1>
          <p className="text-sm text-text-secondary mt-1">
            Your personal OS at a glance. Click widgets to toggle visibility.
          </p>
        </div>

        {/* Widget Grid */}
        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 8 }).map((_, i) => (
              <div key={i} className="h-28 rounded-xl bg-surface-2 border border-border animate-pulse" />
            ))}
          </div>
        ) : stats ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {WIDGETS.filter(w => visibleWidgets.includes(w.id)).map(widget => {
              const Icon = widget.icon;
              const value = widget.getValue(stats);
              return (
                <div
                  key={widget.id}
                  className="group relative rounded-xl bg-surface-2 border border-border p-5 hover:border-border-hover transition-all duration-200 cursor-default"
                >
                  <button
                    onClick={() => toggleWidget(widget.id)}
                    className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 text-text-tertiary hover:text-danger text-xs transition-opacity"
                    title="Hide widget"
                  >
                    ×
                  </button>
                  <div className="flex items-center gap-3 mb-3">
                    <div className={`${widget.color}`}>
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="text-xs text-text-tertiary uppercase tracking-wider font-medium">
                      {widget.label}
                    </span>
                  </div>
                  <p className="text-2xl font-semibold text-text-primary truncate">
                    {value}
                  </p>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="text-center py-12">
            <p className="text-text-secondary">Failed to load stats. Is the server running?</p>
          </div>
        )}

        {/* Hidden widgets restoration */}
        {WIDGETS.filter(w => !visibleWidgets.includes(w.id)).length > 0 && (
          <div className="mt-6 flex flex-wrap gap-2">
            <span className="text-xs text-text-tertiary self-center mr-2">Hidden:</span>
            {WIDGETS.filter(w => !visibleWidgets.includes(w.id)).map(w => (
              <button
                key={w.id}
                onClick={() => toggleWidget(w.id)}
                className="text-xs px-2 py-1 rounded-md bg-surface-3 text-text-secondary hover:text-text-primary hover:bg-surface-4 transition-colors"
              >
                + {w.label}
              </button>
            ))}
          </div>
        )}

        {/* Quick Actions */}
        <div className="mt-10">
          <h2 className="text-lg font-medium text-text-primary mb-4">Quick Actions</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <a
              href="/chat"
              className="flex items-center gap-3 p-4 rounded-xl bg-surface-2 border border-border hover:border-border-hover transition-all duration-200"
            >
              <MessagesSquare className="h-5 w-5 text-text-secondary" />
              <div>
                <p className="text-sm font-medium text-text-primary">New Chat</p>
                <p className="text-xs text-text-tertiary">Start a conversation</p>
              </div>
            </a>
            <a
              href="/tools"
              className="flex items-center gap-3 p-4 rounded-xl bg-surface-2 border border-border hover:border-border-hover transition-all duration-200"
            >
              <Wrench className="h-5 w-5 text-text-secondary" />
              <div>
                <p className="text-sm font-medium text-text-primary">View Tools</p>
                <p className="text-xs text-text-tertiary">{stats?.tools_registered || 0} tools available</p>
              </div>
            </a>
            <a
              href="/memory"
              className="flex items-center gap-3 p-4 rounded-xl bg-surface-2 border border-border hover:border-border-hover transition-all duration-200"
            >
              <Brain className="h-5 w-5 text-text-secondary" />
              <div>
                <p className="text-sm font-medium text-text-primary">Explore Memory</p>
                <p className="text-xs text-text-tertiary">{stats?.memories || 0} stored items</p>
              </div>
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
