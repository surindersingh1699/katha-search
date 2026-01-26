import { SearchResult } from '../services/api';

interface ResultCardProps {
  result: SearchResult;
  onPlay: (result: SearchResult) => void;
}

export function ResultCard({ result, onPlay }: ResultCardProps) {
  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return mins + ':' + secs.toString().padStart(2, '0');
  };

  return (
    <div className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
      <div className="mb-4">
        {result.gurbani_gurmukhi && (
          <p className="text-xl font-semibold text-amber-800 gurmukhi mb-2">
            {result.gurbani_gurmukhi}
          </p>
        )}
        <p className="text-gray-700">{result.gurbani_tuk}</p>
        {result.gurbani_source && (
          <span className="inline-block mt-2 px-2 py-1 bg-amber-100 text-amber-800 text-sm rounded">
            {result.gurbani_source}
          </span>
        )}
      </div>

      {result.katha_preview && (
        <div className="mb-4 p-3 bg-gray-50 rounded-lg">
          <p className="text-gray-600 text-sm line-clamp-3 gurmukhi">
            {result.katha_preview}
          </p>
        </div>
      )}

      <div className="flex items-center justify-between">
        <div className="text-sm text-gray-500">
          <span>{formatTime(result.start_timestamp)} - {formatTime(result.end_timestamp)}</span>
          <span className="mx-2">|</span>
          <span>Score: {Math.round(result.relevance_score * 100)}%</span>
        </div>
        
        <button
          onClick={() => onPlay(result)}
          className="flex items-center gap-2 px-4 py-2 bg-amber-600 text-white rounded-lg hover:bg-amber-700 transition-colors"
        >
          <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path d="M6.3 2.841A1.5 1.5 0 004 4.11V15.89a1.5 1.5 0 002.3 1.269l9.344-5.89a1.5 1.5 0 000-2.538L6.3 2.84z" />
          </svg>
          Play
        </button>
      </div>
    </div>
  );
}
