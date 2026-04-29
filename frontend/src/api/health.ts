import { get } from './client';

export interface HealthResponse {
  status: string;
  services: Record<string, boolean>;
  storage: {
    memories: number;
    document_chunks: number;
  };
}

export function getHealth(): Promise<HealthResponse> {
  return get<HealthResponse>('/health');
}
