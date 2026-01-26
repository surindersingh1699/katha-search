import { useState, FormEvent } from 'react';

type SearchMode = 'gurbani' | 'katha' | 'combined';

interface SearchBarProps {
  onSearch: (query: string, mode: SearchMode) => void;
  loading?: boolean;
}

export function SearchBar({ onSearch, loading }: SearchBarProps) {
  const [query, setQuery] = useState('');
  const [mode, setMode] = useState<SearchMode>('combined');

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSearch(query, mode);
  };

  const getModeLabel = (m: SearchMode) => {
    if (m === 'combined') return 'All';
    if (m === 'gurbani') return 'Gurbani';
    return 'Katha';
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-3xl mx-auto">
      <div className="flex flex-col gap-4">
        <div className="flex justify-center gap-2">
          {(['combined', 'gurbani', 'katha'] as SearchMode[]).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={mode === m
                ? 'px-4 py-2 rounded-full text-sm font-medium transition-colors bg-amber-600 text-white'
                : 'px-4 py-2 rounded-full text-sm font-medium transition-colors bg-gray-100 text-gray-700 hover:bg-gray-200'
              }
            >
              {getModeLabel(m)}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search for Gurbani or katha explanation..."
            className="flex-1 px-4 py-3 text-lg border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-transparent gurmukhi"
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="px-6 py-3 bg-amber-600 text-white rounded-lg font-medium hover:bg-amber-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>
      </div>
    </form>
  );
}
