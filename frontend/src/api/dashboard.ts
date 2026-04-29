import { get } from './client';

export interface DashboardStats {
  memories: number;
  documents: number;
  sessions: number;
  tools_registered: number;
  tool_executions: number;
  notes: number;
  model: string;
  iot_provider: string;
}

export interface Session {
  session_id: string;
  last_active: string | null;
  message_count: number;
  preview: string;
}

export interface Tool {
  name: string;
  description: string;
}

export interface ToolExecution {
  tool_name: string;
  success: boolean;
  duration_ms: number;
  error: string | null;
  created_at: string | null;
}

export interface AppSettings {
  app_name: string;
  model: string;
  ollama_url: string;
  timezone: string;
  iot_provider: string;
  scheduler_enabled: boolean;
  tts_provider: string;
  services: Record<string, boolean>;
}

export function getDashboardStats(): Promise<DashboardStats> {
  return get<DashboardStats>('/dashboard/stats');
}

export function getSessions(limit = 20): Promise<{ sessions: Session[] }> {
  return get<{ sessions: Session[] }>(`/dashboard/sessions?limit=${limit}`);
}

export function getSettings(): Promise<AppSettings> {
  return get<AppSettings>('/dashboard/settings');
}

export function getTools(): Promise<{ count: number; tools: Tool[] }> {
  return get<{ count: number; tools: Tool[] }>('/tools');
}

export function getToolHistory(limit = 50): Promise<{ count: number; executions: ToolExecution[] }> {
  return get<{ count: number; executions: ToolExecution[] }>(`/tools/history?limit=${limit}`);
}
