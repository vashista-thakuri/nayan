import { useState, useEffect } from 'react';
import { Wrench, CheckCircle, XCircle, Clock } from 'lucide-react';
import { getTools, getToolHistory, type Tool, type ToolExecution } from '../api/dashboard';

export function Tools() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [history, setHistory] = useState<ToolExecution[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<'registry' | 'history'>('registry');

  useEffect(() => {
    Promise.all([getTools(), getToolHistory(30)])
      .then(([toolsData, historyData]) => {
        setTools(toolsData.tools);
        setHistory(historyData.executions);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="max-w-4xl mx-auto">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold text-text-primary">Tools</h1>
          <p className="text-sm text-text-secondary mt-1">
            {tools.length} tools registered. Nayan's arsenal for getting things done.
          </p>
        </div>

        {/* Tabs */}
        <div className="flex items-center gap-1 mb-6 border-b border-border">
          <button
            onClick={() => setTab('registry')}
            className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 -mb-px ${
              tab === 'registry'
                ? 'text-text-primary border-white'
                : 'text-text-tertiary border-transparent hover:text-text-secondary'
            }`}
          >
            Registry ({tools.length})
          </button>
          <button
            onClick={() => setTab('history')}
            className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 -mb-px ${
              tab === 'history'
                ? 'text-text-primary border-white'
                : 'text-text-tertiary border-transparent hover:text-text-secondary'
            }`}
          >
            History ({history.length})
          </button>
        </div>

        {loading ? (
          <div className="space-y-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="h-16 rounded-lg bg-surface-2 border border-border animate-pulse" />
            ))}
          </div>
        ) : tab === 'registry' ? (
          <div className="space-y-2">
            {tools.map(tool => (
              <div
                key={tool.name}
                className="flex items-start gap-3 p-4 rounded-lg bg-surface-2 border border-border hover:border-border-hover transition-colors"
              >
                <Wrench className="h-4 w-4 mt-0.5 text-text-tertiary shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-text-primary font-mono">
                    {tool.name}
                  </p>
                  <p className="text-xs text-text-secondary mt-0.5 line-clamp-2">
                    {tool.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="space-y-2">
            {history.length === 0 ? (
              <p className="text-sm text-text-tertiary text-center py-8">
                No tool executions yet. Start a conversation to see activity here.
              </p>
            ) : (
              history.map((exec, i) => (
                <div
                  key={i}
                  className="flex items-center gap-3 p-3 rounded-lg bg-surface-2 border border-border"
                >
                  {exec.success ? (
                    <CheckCircle className="h-4 w-4 text-success shrink-0" />
                  ) : (
                    <XCircle className="h-4 w-4 text-danger shrink-0" />
                  )}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-mono text-text-primary truncate">
                      {exec.tool_name}
                    </p>
                    {exec.error && (
                      <p className="text-xs text-danger truncate">{exec.error}</p>
                    )}
                  </div>
                  <div className="flex items-center gap-2 text-xs text-text-tertiary shrink-0">
                    {exec.duration_ms > 0 && (
                      <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {exec.duration_ms.toFixed(0)}ms
                      </span>
                    )}
                    {exec.created_at && (
                      <span>{new Date(exec.created_at).toLocaleTimeString()}</span>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
}
