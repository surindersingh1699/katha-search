import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || '';

export interface SearchResult {
  chunk_id: string;
  gurbani_tuk: string;
  gurbani_gurmukhi: string;
  gurbani_source: string;
  katha_preview: string;
  audio_file: string;
  start_timestamp: number;
  end_timestamp: number;
  relevance_score: number;
  audio_url?: string;
}

export interface SearchResponse {
  query: string;
  total_results: number;
  results: SearchResult[];
}

export const searchGurbani = async (query: string, limit = 10): Promise<SearchResponse> => {
  const response = await axios.get(`${API_BASE}/api/search/gurbani`, {
    params: { query, limit }
  });
  return response.data;
};

export const searchKatha = async (query: string, limit = 10): Promise<SearchResponse> => {
  const response = await axios.get(`${API_BASE}/api/search/katha`, {
    params: { query, limit }
  });
  return response.data;
};

export const searchCombined = async (query: string, limit = 10): Promise<SearchResponse> => {
  const response = await axios.get(`${API_BASE}/api/search/combined`, {
    params: { query, limit }
  });
  return response.data;
};

export const getAudioUrl = async (chunkId: string): Promise<string> => {
  const response = await axios.get(`${API_BASE}/api/audio/${chunkId}`);
  return response.data.url;
};
