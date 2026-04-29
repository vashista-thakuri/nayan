import { useState } from 'react';
import type { FormEvent } from 'react';
import { Search, Trash2, Plus, X } from 'lucide-react';
import { searchMemories, storeMemory, deleteMemory } from '../api/memory';
import type { MemoryResult } from '../api/memory';

const CATEGORIES = ['general', 'personal', 'work', 'ideas', 'reference'];

export function Memory() {
  const [searchQuery, setSearchQuery] = useState('');
  const [results, setResults] = useState<MemoryResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  const [showStoreForm, setShowStoreForm] = useState(false);
  const [storeText, setStoreText] = useState('');
  const [storeCategory, setStoreCategory] = useState('general');
  const [isStoring, setIsStoring] = useState(false);
  const [storeSuccess, setStoreSuccess] = useState('');

  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleSearch = async (e?: FormEvent) => {
    e?.preventDefault();
    if (!searchQuery.trim()) return;

    setIsSearching(true);
    setHasSearched(true);
    try {
      const data = await searchMemories(searchQuery.trim());
      setResults(data.results);
    } catch {
      setResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  const handleStore = async (e: FormEvent) => {
    e.preventDefault();
    if (!storeText.trim()) return;

    setIsStoring(true);
    setStoreSuccess('');
    try {
      const res = await storeMemory(storeText.trim(), storeCategory);
      setStoreSuccess(`Stored: ${res.id.slice(0, 8)}`);
      setStoreText('');
      setTimeout(() => setStoreSuccess(''), 3000);
    } catch {
      setStoreSuccess('Failed to store');
    } finally {
      setIsStoring(false);
    }
  };

  const handleDelete = async (id: string) => {
    setDeletingId(id);
    try {
      await deleteMemory(id);
      setResults((prev) => prev.filter((r) => r.id !== id));
    } catch {
      // silently fail
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-2xl mx-auto px-4 py-6 space-y-5">
          {/* Header row */}
          <div className="flex items-center justify-between">
            <h1 className="text-base font-medium text-text-primary">Memory</h1>
            <button
              onClick={() => setShowStoreForm(!showStoreForm)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs text-text-secondary hover:text-text-primary bg-surface-3 hover:bg-surface-4 border border-border transition-colors"
            >
              {showStoreForm ? <X className="h-3 w-3" /> : <Plus className="h-3 w-3" />}
              {showStoreForm ? 'Cancel' : 'Store new'}
            </button>
          </div>

          {/* Store form */}
          {showStoreForm && (
            <div className="rounded-lg border border-border bg-surface-2 p-4 animate-fade-up">
              <form onSubmit={handleStore} className="space-y-3">
                <textarea
                  value={storeText}
                  onChange={(e) => setStoreText(e.target.value)}
                  placeholder="Enter something to remember..."
                  rows={3}
                  className="w-full rounded-md border border-border bg-surface-1 px-3 py-2 text-sm text-text-primary placeholder:text-text-tertiary focus:border-border-hover focus:outline-none resize-none"
                />
                <div className="flex items-center gap-3">
                  <select
                    value={storeCategory}
                    onChange={(e) => setStoreCategory(e.target.value)}
                    className="rounded-md border border-border bg-surface-1 px-2.5 py-1.5 text-xs text-text-secondary focus:border-border-hover focus:outline-none"
                  >
                    {CATEGORIES.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                  <button
                    type="submit"
                    disabled={!storeText.trim() || isStoring}
                    className="rounded-md bg-white text-black px-3 py-1.5 text-xs font-medium disabled:opacity-30 hover:bg-gray-200 transition-colors"
                  >
                    {isStoring ? 'Saving...' : 'Save'}
                  </button>
                  {storeSuccess && (
                    <span className="text-xs text-success">{storeSuccess}</span>
                  )}
                </div>
              </form>
            </div>
          )}

          {/* Search */}
          <form onSubmit={handleSearch} className="flex items-center gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-text-tertiary" />
              <input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search memories..."
                className="w-full rounded-lg border border-border bg-surface-2 pl-9 pr-3 py-2 text-sm text-text-primary placeholder:text-text-tertiary focus:border-border-hover focus:outline-none transition-colors"
              />
            </div>
            <button
              type="submit"
              disabled={!searchQuery.trim() || isSearching}
              className="rounded-lg bg-surface-3 border border-border px-4 py-2 text-sm text-text-secondary hover:text-text-primary hover:border-border-hover disabled:opacity-30 transition-colors"
            >
              {isSearching ? '...' : 'Search'}
            </button>
          </form>

          {/* Results */}
          {isSearching && (
            <div className="flex justify-center py-8">
              <div className="flex items-center gap-1">
                <span className="inline-block h-1.5 w-1.5 rounded-full bg-text-tertiary" style={{ animation: 'blink 1.2s infinite' }} />
                <span className="inline-block h-1.5 w-1.5 rounded-full bg-text-tertiary" style={{ animation: 'blink 1.2s infinite 0.2s' }} />
                <span className="inline-block h-1.5 w-1.5 rounded-full bg-text-tertiary" style={{ animation: 'blink 1.2s infinite 0.4s' }} />
              </div>
            </div>
          )}

          {!isSearching && hasSearched && results.length === 0 && (
            <div className="text-center py-12">
              <p className="text-sm text-text-tertiary">No results found.</p>
            </div>
          )}

          {!isSearching && results.length > 0 && (
            <div className="space-y-1">
              <p className="text-xs text-text-tertiary mb-2">
                {results.length} result{results.length !== 1 ? 's' : ''}
              </p>
              {results.map((result) => (
                <div
                  key={result.id}
                  className="group flex items-start justify-between gap-3 rounded-lg border border-border bg-surface-2 px-4 py-3 hover:border-border-hover transition-colors"
                >
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-text-primary leading-relaxed break-words">
                      {result.text}
                    </p>
                    <div className="flex items-center gap-3 mt-2">
                      {result.metadata?.category && (
                        <span className="text-[11px] text-text-tertiary font-mono">
                          {result.metadata.category}
                        </span>
                      )}
                      {result.score !== undefined && (
                        <span className="text-[11px] text-text-tertiary">
                          {(result.score * 100).toFixed(0)}% match
                        </span>
                      )}
                    </div>
                  </div>
                  <button
                    onClick={() => handleDelete(result.id)}
                    disabled={deletingId === result.id}
                    className="opacity-0 group-hover:opacity-100 p-1.5 text-text-tertiary hover:text-danger rounded-md transition-all"
                    title="Delete memory"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Empty state */}
          {!hasSearched && !showStoreForm && (
            <div className="text-center py-16">
              <p className="text-sm text-text-secondary mb-1">
                Search through stored memories
              </p>
              <p className="text-xs text-text-tertiary">
                Memories help the assistant provide personalized responses.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
