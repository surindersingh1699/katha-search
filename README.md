# Katha Search

Search through Punjabi Katha audio by Gurbani reference or semantic content.

## Overview

Katha Search indexes religious discourse (katha) audio from gurmatveechar.com, detects Gurbani verses, and enables semantic search to find and play specific audio segments.

## Features

- **Audio Indexing**: Download and process katha MP3 files
- **Transcription**: Convert Punjabi audio to text with timestamps
- **Gurbani Detection**: Identify Gurbani verses using hybrid AI approach
- **Semantic Search**: Find relevant katha by meaning or Gurbani reference
- **Audio Playback**: Stream audio at precise timestamps

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python + FastAPI |
| Transcription | Groq Whisper Large v3 Turbo |
| Vector DB | Pinecone |
| Audio Storage | Cloudflare R2 |
| Frontend | React + Vite + TailwindCSS |

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- API Keys: Groq, Pinecone, Cloudflare R2

### Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/katha-search.git
cd katha-search

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Run the backend
uvicorn src.api.main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
katha-search/
├── src/
│   ├── scraper/          # MP3 download logic
│   ├── transcription/    # Groq Whisper integration
│   ├── gurbani/          # Gurbani detection
│   ├── processing/       # Chunking pipeline
│   ├── database/         # Pinecone operations
│   ├── storage/          # Cloudflare R2 client
│   └── api/              # FastAPI routes
├── frontend/             # React application
├── docs/                 # Documentation
└── data/                 # Local data storage
```

## Documentation

See the [docs/](docs/) folder for detailed documentation:

- [Architecture](docs/architecture.md)
- [Step 1: Scraper](docs/01-scraper.md)
- [Step 2: Transcription](docs/02-transcription.md)
- [Step 3: Gurbani Detection](docs/03-gurbani-detection.md)
- [Step 4: Chunking](docs/04-chunking.md)
- [Step 5: Vector Database](docs/05-vector-database.md)
- [Step 6: Audio Storage](docs/06-audio-storage.md)
- [Step 7: API](docs/07-api.md)
- [Step 8: Frontend](docs/08-frontend.md)

## Cost Estimate (POC)

| Service | Cost |
|---------|------|
| Groq Whisper (5 hrs) | ~$0.20 |
| Pinecone | Free tier |
| Cloudflare R2 | ~$0.02 |
| **Total** | **~$0.22** |

## License

MIT

## Acknowledgments

- [GurbaniNow](https://gurbaninow.com/) - Gurbani database API
- [GurmatVeechar](https://gurmatveechar.com/) - Audio source
