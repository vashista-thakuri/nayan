import { useState, useRef, useEffect, useCallback } from 'react';
import type { FormEvent, KeyboardEvent } from 'react';
import { ArrowUp, RotateCcw, ArrowDown } from 'lucide-react';
import { streamMessage } from '../api/chat';
import { Markdown } from '../components/Markdown';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
}

const STORAGE_KEY = 'nayan_chat_sessions';

function loadSession(sessionId: string): Message[] {
  try {
    const data = localStorage.getItem(STORAGE_KEY);
    if (!data) return [];
    const sessions = JSON.parse(data);
    return sessions[sessionId] || [];
  } catch {
    return [];
  }
}

function saveSession(sessionId: string, messages: Message[]) {
  try {
    const data = localStorage.getItem(STORAGE_KEY);
    const sessions = data ? JSON.parse(data) : {};
    sessions[sessionId] = messages.slice(-100); // Keep last 100 messages per session
    // Limit total stored sessions
    const keys = Object.keys(sessions);
    if (keys.length > 20) {
      delete sessions[keys[0]];
    }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
  } catch {
    // Silently fail if storage is full
  }
}

export function Chat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [showScrollBtn, setShowScrollBtn] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Load persisted session
  useEffect(() => {
    if (sessionId) {
      const saved = loadSession(sessionId);
      if (saved.length > 0 && messages.length === 0) {
        setMessages(saved);
      }
    }
  }, [sessionId]);

  // Persist messages when they change
  useEffect(() => {
    if (sessionId && messages.length > 0) {
      saveSession(sessionId, messages);
    }
  }, [messages, sessionId]);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    if (!showScrollBtn) scrollToBottom();
  }, [messages, streamingContent, showScrollBtn, scrollToBottom]);

  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  const handleScroll = () => {
    const container = messagesContainerRef.current;
    if (!container) return;
    const isNearBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight < 80;
    setShowScrollBtn(!isNearBottom);
  };

  const autoResize = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 200) + 'px';
  };

  const handleSubmit = async (e?: FormEvent) => {
    e?.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      content: trimmed,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
    setIsLoading(true);
    setStreamingContent('');

    try {
      let fullContent = '';
      await streamMessage(
        trimmed,
        sessionId,
        (chunk) => {
          fullContent += chunk;
          setStreamingContent(fullContent);
        },
        (newSessionId) => {
          setSessionId(newSessionId);
          const assistantMessage: Message = {
            id: crypto.randomUUID(),
            role: 'assistant',
            content: fullContent,
          };
          setMessages((prev) => [...prev, assistantMessage]);
          setStreamingContent('');
        },
        (error) => {
          const errorMessage: Message = {
            id: crypto.randomUUID(),
            role: 'assistant',
            content: `Failed: ${error}. Make sure the server is running.`,
          };
          setMessages((prev) => [...prev, errorMessage]);
          setStreamingContent('');
        },
      );
    } catch {
      // If streaming fails entirely, fall back
      if (!streamingContent) {
        const errorMessage: Message = {
          id: crypto.randomUUID(),
          role: 'assistant',
          content: 'Connection failed. Make sure the server is running.',
        };
        setMessages((prev) => [...prev, errorMessage]);
      }
    } finally {
      setIsLoading(false);
      setStreamingContent('');
      textareaRef.current?.focus();
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleNewSession = () => {
    setMessages([]);
    setSessionId(undefined);
    setStreamingContent('');
    textareaRef.current?.focus();
  };

  return (
    <div className="flex h-full flex-col">
      {/* Messages area */}
      <div
        ref={messagesContainerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto"
      >
        {messages.length === 0 ? (
          <div className="flex h-full items-center justify-center px-4">
            <div className="text-center">
              <div className="inline-flex h-12 w-12 items-center justify-center rounded-full bg-surface-3 mb-4">
                <span className="text-lg font-semibold text-text-primary">N</span>
              </div>
              <p className="text-text-secondary text-sm">
                Send a message to start a conversation.
              </p>
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto px-4 py-6 space-y-6">
            {messages.map((msg) => (
              <div key={msg.id} className="animate-fade-up">
                <div className="flex items-start gap-3">
                  {/* Role indicator */}
                  <div
                    className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-[11px] font-medium ${
                      msg.role === 'user'
                        ? 'bg-surface-4 text-text-secondary'
                        : 'bg-white text-black'
                    }`}
                  >
                    {msg.role === 'user' ? 'Y' : 'N'}
                  </div>

                  {/* Message content */}
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-medium text-text-tertiary mb-1">
                      {msg.role === 'user' ? 'You' : 'Nayan'}
                    </p>
                    <div className="text-sm text-text-primary leading-relaxed break-words">
                      {msg.role === 'assistant' ? (
                        <Markdown content={msg.content} />
                      ) : (
                        <span className="whitespace-pre-wrap">{msg.content}</span>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="animate-fade-up">
                <div className="flex items-start gap-3">
                  <div className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-white text-black text-[11px] font-medium">
                    N
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-medium text-text-tertiary mb-1">Nayan</p>
                    {streamingContent ? (
                      <div className="text-sm text-text-primary leading-relaxed break-words">
                        <Markdown content={streamingContent} />
                        <span className="inline-block w-1.5 h-4 bg-text-tertiary animate-pulse ml-0.5" />
                      </div>
                    ) : (
                      <div className="flex items-center gap-1">
                        <span className="inline-block h-1.5 w-1.5 rounded-full bg-text-tertiary" style={{ animation: 'blink 1.2s infinite' }} />
                        <span className="inline-block h-1.5 w-1.5 rounded-full bg-text-tertiary" style={{ animation: 'blink 1.2s infinite 0.2s' }} />
                        <span className="inline-block h-1.5 w-1.5 rounded-full bg-text-tertiary" style={{ animation: 'blink 1.2s infinite 0.4s' }} />
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Scroll to bottom */}
      {showScrollBtn && (
        <div className="flex justify-center -mt-10 relative z-10">
          <button
            onClick={scrollToBottom}
            className="rounded-full bg-surface-3 border border-border p-1.5 text-text-secondary hover:text-text-primary hover:border-border-hover transition-colors"
            aria-label="Scroll to bottom"
          >
            <ArrowDown className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Input area */}
      <div className="border-t border-border px-4 py-4">
        <div className="max-w-3xl mx-auto">
          <form onSubmit={handleSubmit} className="relative">
            <div className="flex items-end gap-2 rounded-xl border border-border bg-surface-2 px-4 py-3 focus-within:border-border-hover transition-colors">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => {
                  setInput(e.target.value);
                  autoResize();
                }}
                onKeyDown={handleKeyDown}
                placeholder="Send a message"
                disabled={isLoading}
                rows={1}
                className="flex-1 resize-none bg-transparent text-sm text-text-primary placeholder:text-text-tertiary focus:outline-none disabled:opacity-50 leading-relaxed"
              />
              <div className="flex items-center gap-1.5 shrink-0">
                {messages.length > 0 && (
                  <button
                    type="button"
                    onClick={handleNewSession}
                    className="p-1.5 rounded-md text-text-tertiary hover:text-text-primary hover:bg-surface-4 transition-colors"
                    title="New conversation"
                  >
                    <RotateCcw className="h-4 w-4" />
                  </button>
                )}
                <button
                  type="submit"
                  disabled={!input.trim() || isLoading}
                  className="flex h-7 w-7 items-center justify-center rounded-lg bg-white text-black disabled:opacity-30 disabled:cursor-not-allowed hover:bg-gray-200 transition-colors"
                >
                  <ArrowUp className="h-4 w-4" />
                </button>
              </div>
            </div>
          </form>
          <p className="text-[11px] text-text-tertiary text-center mt-2">
            Nayan can make mistakes. Check important info.
          </p>
        </div>
      </div>
    </div>
  );
}
