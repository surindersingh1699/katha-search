# API Documentation

## Overview

The Katha-Search API provides RESTful endpoints for searching and retrieving Katha audio content. Built with FastAPI, it offers automatic OpenAPI documentation and async support.

## Base URL

```
Development: http://localhost:8000
Production: https://api.katha-search.com (planned)
```

## Authentication

API authentication is planned for future implementation. Currently, endpoints are open for development purposes.

```
Authorization: Bearer <api_key>
```

---

## Endpoints

### Search Endpoints

#### `GET /search`

Semantic search across all indexed Katha content.

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| q | string | Yes | - | Search query text |
| limit | integer | No | 10 | Maximum results (1-100) |
| offset | integer | No | 0 | Pagination offset |
| volume | string | No | - | Filter by volume name |
| language | string | No | - | Filter by language (pa/hi/en) |
| has_gurbani | boolean | No | - | Filter for Gurbani content |

**Example Request:**

```bash
curl "http://localhost:8000/search?q=mool%20mantar&limit=5&has_gurbani=true"
```

**Example Response:**

```json
{
  "query": "mool mantar",
  "total": 42,
  "limit": 5,
  "offset": 0,
  "results": [
    {
      "id": "ang_001_chunk_003",
      "score": 0.92,
      "audio_file": "Ang_001_to_010.mp3",
      "volume": "SGGS_Larivaar_Katha",
      "timestamp_start": 45.5,
      "timestamp_end": 78.2,
      "text": "Mool Mantar begins with Ik Onkar...",
      "gurbani_ref": "SGGS:1",
      "gurbani_gurmukhi": "ੴ ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ...",
      "language": "pa"
    }
  ]
}
```

---

#### `GET /search/gurbani`

Search specifically by Gurbani reference or line.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| line | string | No* | Gurbani line (Gurmukhi or transliteration) |
| ang | integer | No* | Ang (page) number in SGGS |
| first_letters | string | No* | First letters of each word |
| limit | integer | No | Maximum results (default: 10) |

*At least one of `line`, `ang`, or `first_letters` is required.

**Example Request:**

```bash
# Search by first letters
curl "http://localhost:8000/search/gurbani?first_letters=jjss&limit=5"

# Search by Ang
curl "http://localhost:8000/search/gurbani?ang=1&limit=10"
```

**Example Response:**

```json
{
  "gurbani_matches": [
    {
      "gurmukhi": "ਜਪੁ ਜੀ ਸਾਹਿਬ",
      "transliteration": "Jap Ji Sahib",
      "source": "SGGS:1",
      "katha_results": [
        {
          "audio_file": "Ang_001.mp3",
          "volume": "SGGS_Katha",
          "timestamp_start": 120.5,
          "text": "Explanation of Japji Sahib...",
          "score": 0.89
        }
      ]
    }
  ],
  "total": 15
}
```

---

### Audio Endpoints

#### `GET /audio`

List all available audio files.

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| volume | string | No | - | Filter by volume |
| limit | integer | No | 50 | Maximum results |
| offset | integer | No | 0 | Pagination offset |

**Example Response:**

```json
{
  "total": 250,
  "limit": 50,
  "offset": 0,
  "audio_files": [
    {
      "filename": "Ang_001_to_010.mp3",
      "volume": "SGGS_Larivaar_Katha",
      "title": "Ang 001 to 010 Katha",
      "ang": "001-010",
      "duration": 3600.5,
      "url": "/audio/SGGS_Larivaar_Katha/Ang_001_to_010.mp3"
    }
  ]
}
```

---

#### `GET /audio/{audio_id}`

Get metadata for a specific audio file.

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| audio_id | string | Audio filename or ID |

**Example Response:**

```json
{
  "filename": "Ang_001_to_010.mp3",
  "volume": "SGGS_Larivaar_Katha",
  "title": "Ang 001 to 010 Katha",
  "ang": "001-010",
  "speaker": "Sant Gurbachan Singh",
  "duration": 3600.5,
  "size_bytes": 86400000,
  "download_date": "2024-01-15T10:30:00Z",
  "stream_url": "https://r2.example.com/audio/...",
  "transcript_available": true
}
```

---

#### `GET /audio/{audio_id}/stream`

Stream audio file (redirects to presigned URL).

**Response:** 302 Redirect to audio stream URL

---

### Transcript Endpoints

#### `GET /transcripts/{audio_id}`

Get full transcript for an audio file.

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| audio_id | string | Audio filename or ID |

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| format | string | No | json | Response format (json/srt/vtt) |

**Example Response (JSON):**

```json
{
  "audio_file": "Ang_001_to_010.mp3",
  "language": "pa",
  "duration": 3600.5,
  "full_text": "Complete transcribed text...",
  "segments": [
    {
      "start": 0.0,
      "end": 15.5,
      "text": "Waheguru Ji Ka Khalsa...",
      "gurbani_match": null
    },
    {
      "start": 15.5,
      "end": 45.0,
      "text": "Ik Onkar Satnam...",
      "gurbani_match": {
        "gurmukhi": "ੴ ਸਤਿ ਨਾਮੁ",
        "source": "SGGS:1",
        "confidence": 0.95
      }
    }
  ]
}
```

**Example Response (SRT format):**

```
1
00:00:00,000 --> 00:00:15,500
Waheguru Ji Ka Khalsa...

2
00:00:15,500 --> 00:00:45,000
Ik Onkar Satnam...
```

---

#### `GET /transcripts/{audio_id}/segment`

Get specific segment by timestamp.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| start | float | Yes | Start time in seconds |
| end | float | No | End time (defaults to end of segment) |

**Example Response:**

```json
{
  "audio_file": "Ang_001.mp3",
  "start": 120.5,
  "end": 150.0,
  "text": "Segment text...",
  "gurbani_matches": []
}
```

---

### Volume Endpoints

#### `GET /volumes`

List all available Katha volumes/series.

**Example Response:**

```json
{
  "volumes": [
    {
      "name": "SGGS_Larivaar_Katha",
      "display_name": "Sri Guru Granth Sahib Larivaar Katha",
      "speaker": "Sant Gurbachan Singh Bhindranwale",
      "audio_count": 1430,
      "total_duration_hours": 1200.5,
      "ang_coverage": "1-1430"
    },
    {
      "name": "Dasam_Granth_Katha",
      "display_name": "Dasam Granth Katha",
      "speaker": "Various",
      "audio_count": 200,
      "total_duration_hours": 150.0
    }
  ]
}
```

---

#### `GET /volumes/{volume_name}`

Get details for a specific volume.

**Example Response:**

```json
{
  "name": "SGGS_Larivaar_Katha",
  "display_name": "Sri Guru Granth Sahib Larivaar Katha",
  "speaker": "Sant Gurbachan Singh Bhindranwale",
  "description": "Complete Katha of Sri Guru Granth Sahib...",
  "audio_count": 1430,
  "total_duration_hours": 1200.5,
  "ang_coverage": "1-1430",
  "audio_files": [
    {
      "filename": "Ang_001.mp3",
      "ang": "001",
      "duration": 3600.5
    }
  ]
}
```

---

### Admin Endpoints

#### `POST /admin/transcribe`

Trigger transcription for an audio file.

**Request Body:**

```json
{
  "audio_file": "Ang_001.mp3",
  "language": "pa",
  "force": false
}
```

**Response:**

```json
{
  "status": "queued",
  "audio_file": "Ang_001.mp3",
  "job_id": "abc123"
}
```

---

#### `POST /admin/index`

Index transcribed content to vector database.

**Request Body:**

```json
{
  "audio_file": "Ang_001.mp3",
  "force_reindex": false
}
```

---

#### `GET /admin/stats`

Get system statistics.

**Response:**

```json
{
  "total_audio_files": 1500,
  "total_transcripts": 1450,
  "indexed_vectors": 75000,
  "storage_used_gb": 250.5,
  "last_index_update": "2024-01-15T10:30:00Z"
}
```

---

## Error Responses

### Error Format

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Audio file not found",
    "details": {
      "audio_id": "invalid_file.mp3"
    }
  }
}
```

### Error Codes

| HTTP Status | Code | Description |
|-------------|------|-------------|
| 400 | BAD_REQUEST | Invalid request parameters |
| 401 | UNAUTHORIZED | Missing or invalid API key |
| 404 | NOT_FOUND | Resource not found |
| 422 | VALIDATION_ERROR | Request validation failed |
| 429 | RATE_LIMITED | Too many requests |
| 500 | INTERNAL_ERROR | Server error |

---

## Rate Limiting

| Endpoint Type | Limit |
|---------------|-------|
| Search | 100 requests/minute |
| Audio Stream | 50 requests/minute |
| Admin | 10 requests/minute |

Rate limit headers:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642089600
```

---

## OpenAPI Documentation

Interactive API documentation available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

---

## SDK Examples

### Python

```python
import requests

BASE_URL = "http://localhost:8000"

# Semantic search
response = requests.get(f"{BASE_URL}/search", params={
    "q": "importance of naam simran",
    "limit": 10,
    "has_gurbani": True
})
results = response.json()

for result in results['results']:
    print(f"[{result['score']:.2f}] {result['text'][:100]}...")
```

### JavaScript

```javascript
const BASE_URL = 'http://localhost:8000';

// Semantic search
async function search(query) {
  const params = new URLSearchParams({
    q: query,
    limit: 10,
    has_gurbani: true
  });

  const response = await fetch(`${BASE_URL}/search?${params}`);
  return response.json();
}

// Usage
const results = await search('importance of naam simran');
results.results.forEach(r => {
  console.log(`[${r.score.toFixed(2)}] ${r.text.slice(0, 100)}...`);
});
```
