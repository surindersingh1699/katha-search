import { useState } from 'react';
import { SearchBar } from './components/SearchBar';
import { ResultCard } from './components/ResultCard';
import { AudioPlayer } from './components/AudioPlayer';
import { useSearch } from './hooks/useSearch';
import { SearchResult } from './services/api';

function App() {
  const { results, loading, error, search } = useSearch();
  const [currentTrack, setCurrentTrack] = useState<SearchResult | null>(null);

  const handlePlay = (result: SearchResult) => {
    setCurrentTrack(result);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-amber-700 text-white py-8 px-4">
        <div className="max-w-4xl mx-auto text-center">
          <h1 className="text-3xl font-bold mb-2">Katha Search</h1>
          <p className="text-amber-100">
            Search through Punjabi Katha by Gurbani or semantic content
          </p>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 py-8">
        {/* Search */}
        <div className="mb-8">
          <SearchBar onSearch={search} loading={loading} />
        </div>

        {/* Error */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}

        {/* Results */}
        {results.length > 0 ? (
          <div className="space-y-4">
            <p className="text-gray-600">
              Found {results.length} result{results.length !== 1 ? 's' : ''}
            </p>
            {results.map((result) => (
              <ResultCard
                key={result.chunk_id}
                result={result}
                onPlay={handlePlay}
              />
            ))}
          </div>
        ) : !loading && (
          <div className="text-center py-12 text-gray-500">
            <svg className="w-16 h-16 mx-auto mb-4 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <p className="text-lg">Search for Gurbani or katha explanations</p>
            <p className="text-sm mt-2">Try searching in Gurmukhi or English</p>
          </div>
        )}
      </main>

      {/* Audio Player */}
      <AudioPlayer
        currentTrack={currentTrack}
        onClose={() => setCurrentTrack(null)}
      />

      {/* Footer spacing for audio player */}
      {currentTrack && <div className="h-24" />}
    </div>
  );
}

export default App;
