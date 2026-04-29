import { get, post, del } from './client';

export interface MemoryResult {
  id: string;
  text: string;
  metadata?: Record<string, string>;
  score?: number;
}

export interface StoreResponse {
  id: string;
}

export function searchMemories(query: string, topK = 5): Promise<{ results: MemoryResult[] }> {
  return get<{ results: MemoryResult[] }>(`/memory/search?q=${encodeURIComponent(query)}&top_k=${topK}`);
}

export function storeMemory(text: string, category = 'general'): Promise<StoreResponse> {
  return post<StoreResponse>('/memory/store', { text, category });
}

export function deleteMemory(memoryId: string): Promise<{ deleted: boolean }> {
  return del<{ deleted: boolean }>(`/memory/${memoryId}`);
}
