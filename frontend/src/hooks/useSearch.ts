import { useState, useCallback } from 'react';
import { SearchResult, searchGurbani, searchKatha, searchCombined } from '../services/api';

type SearchMode = 'gurbani' | 'katha' | 'combined';

export function useSearch() {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const search = useCallback(async (query: string, mode: SearchMode = 'combined') => {
    if (!query.trim()) {
      setResults([]);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      let response;
      switch (mode) {
        case 'gurbani':
          response = await searchGurbani(query);
          break;
        case 'katha':
          response = await searchKatha(query);
          break;
        default:
          response = await searchCombined(query);
      }
      setResults(response.results);
    } catch (err) {
      setError('Search failed. Please try again.');
      console.error('Search error:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const clearResults = useCallback(() => {
    setResults([]);
    setError(null);
  }, []);

  return { results, loading, error, search, clearResults };
}
