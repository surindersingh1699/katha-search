# Katha Search - System Architecture

## Overview

Katha Search is a web application that indexes Punjabi katha (religious discourse) audio, detects Gurbani verses, creates searchable chunks, and allows users to search by Gurbani reference or semantic content to find and play specific audio segments.

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DATA INGESTION PIPELINE                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│   │   Scraper    │───▶│  Transcribe  │───▶│   Gurbani    │                  │
│   │ (gurmatveechar)   │  (Groq Whisper)    │  Detection   │                  │
│   └──────────────┘    └──────────────┘    └──────┬───────┘                  │
│                                                  │                          │
│                                                  ▼                          │
│                                           ┌──────────────┐                  │
│                                           │   Chunker    │                  │
│                                           │ (Gurbani +   │                  │
│                                           │   Katha)     │                  │
│                                           └──────┬───────┘                  │
│                                                  │                          │
│                       ┌──────────────────────────┼──────────────────────┐   │
│                       │                          │                      │   │
│                       ▼                          ▼                      │   │
│               ┌──────────────┐           ┌──────────────┐               │   │
│               │   Pinecone   │           │ Cloudflare   │               │   │
│               │  (Vectors)   │           │  R2 (Audio)  │               │   │
│               └──────────────┘           └──────────────┘               │   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                              SEARCH & PLAYBACK                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│   │    React     │───▶│   FastAPI    │───▶│   Pinecone   │                  │
│   │   Frontend   │    │   Backend    │    │   Search     │                  │
│   └──────────────┘    └──────┬───────┘    └──────────────┘                  │
│                              │                                              │
│                              ▼                                              │
│                       ┌──────────────┐                                      │
│                       │ Cloudflare   │                                      │
│                       │  R2 Stream   │                                      │
│                       └──────────────┘                                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Backend** | Python + FastAPI | REST API server |
| **Transcription** | Groq Whisper Large v3 Turbo | Audio to text ($0.04/hr) |
| **Vector DB** | Pinecone | Semantic search (free tier) |
| **Audio Storage** | Cloudflare R2 | Audio streaming (zero egress) |
| **Embeddings** | sentence-transformers | Text to vectors (local) |
| **Frontend** | React + Vite + TailwindCSS | Web UI |

## Data Flow

### Ingestion Flow
1. **Scraper** downloads MP3 files from gurmatveechar.com
2. **Transcriber** converts audio to text with timestamps via Groq API
3. **Gurbani Detector** identifies Gurbani verses using hybrid matching
4. **Chunker** creates segments (Gurbani + explanation) with timestamps
5. **Embedder** converts chunks to vectors
6. **Storage** saves vectors to Pinecone, audio to R2

### Search Flow
1. User enters search query (Gurbani tuk or question)
2. FastAPI receives request, generates query embedding
3. Pinecone returns similar chunks with metadata
4. Frontend displays results with audio player
5. User clicks result → streams audio from R2 at timestamp

## Key Design Decisions

### 1. Hybrid Gurbani Detection
- **Layer 1**: GurbaniNow API for exact matching
- **Layer 2**: RapidFuzz for fuzzy matching (handles transcription errors)
- **Layer 3**: Pattern matching for Gurbani markers

### 2. Chunking Strategy
- Each chunk = Gurbani verse + following explanation
- Repeated pangatis consolidated (first/last timestamp)
- Timestamps enable precise audio playback

### 3. Dual Search Modes
- **Gurbani Search**: Match by verse reference
- **Semantic Search**: Match by meaning/content

## External Services

| Service | Purpose | Pricing |
|---------|---------|---------|
| Groq | Whisper transcription | $0.04/hour |
| Pinecone | Vector storage | Free (100K vectors) |
| Cloudflare R2 | Audio storage | $0.015/GB, zero egress |
| GurbaniNow API | Gurbani database | Free |
