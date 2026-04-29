import { post } from './client';

export interface ChatRequest {
  message: string;
  session_id?: string;
}

export interface ChatResponse {
  response: string;
  session_id: string;
}

export function sendMessage(message: string, sessionId?: string): Promise<ChatResponse> {
  return post<ChatResponse>('/chat', {
    message,
    session_id: sessionId,
  });
}

/**
 * Stream a chat response via SSE. Calls onChunk for each text fragment,
 * and onDone with the session_id when complete.
 */
export async function streamMessage(
  message: string,
  sessionId: string | undefined,
  onChunk: (text: string) => void,
  onDone: (sessionId: string) => void,
  onError?: (error: string) => void,
): Promise<void> {
  const res = await fetch('/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  });

  if (!res.ok) {
    const err = await res.text();
    onError?.(err || `Stream failed: ${res.status}`);
    return;
  }

  const reader = res.body?.getReader();
  if (!reader) {
    onError?.('No response body');
    return;
  }

  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.type === 'chunk') {
            onChunk(data.content);
          } else if (data.type === 'done') {
            onDone(data.session_id);
          } else if (data.type === 'error') {
            onError?.(data.content);
          }
        } catch {
          // Skip malformed JSON
        }
      }
    }
  }
}
