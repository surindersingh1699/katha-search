# Storage Documentation

## Overview

Katha-Search uses a hybrid storage strategy combining local filesystem storage for development and Cloudflare R2 for production deployment. This document covers both storage mechanisms and their configurations.

## Storage Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          STORAGE ARCHITECTURE                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌───────────────────────────────┐    ┌───────────────────────────────┐    │
│  │      LOCAL STORAGE            │    │      CLOUD STORAGE            │    │
│  │                               │    │                               │    │
│  │  ┌─────────────────────────┐  │    │  ┌─────────────────────────┐  │    │
│  │  │    data/audio/          │  │    │  │    Cloudflare R2        │  │    │
│  │  │    - MP3 files          │  │◀──▶│  │    - Audio bucket       │  │    │
│  │  │    - metadata.json      │  │    │  │    - S3-compatible API  │  │    │
│  │  └─────────────────────────┘  │    │  └─────────────────────────┘  │    │
│  │                               │    │                               │    │
│  │  ┌─────────────────────────┐  │    │  ┌─────────────────────────┐  │    │
│  │  │  data/transcripts/      │  │    │  │    Pinecone             │  │    │
│  │  │    - JSON transcripts   │  │◀──▶│  │    - Vector embeddings  │  │    │
│  │  │    - Segment data       │  │    │  │    - Metadata           │  │    │
│  │  └─────────────────────────┘  │    │  └─────────────────────────┘  │    │
│  │                               │    │                               │    │
│  └───────────────────────────────┘    └───────────────────────────────┘    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Local Storage

### Directory Structure

```
data/
├── audio/
│   ├── metadata.json           # Audio file metadata index
│   ├── volume_name/
│   │   ├── file1.mp3
│   │   ├── file2.mp3
│   │   └── ...
│   └── another_volume/
│       └── ...
└── transcripts/
    ├── file1.mp3.json          # Transcript for file1.mp3
    ├── file2.mp3.json          # Transcript for file2.mp3
    └── ...
```

### Audio Storage

#### File Organization
- Audio files are organized by volume/series
- Original filenames preserved from source
- Subdirectories created per volume

#### Metadata Index (`metadata.json`)

```json
[
  {
    "filename": "Ang_001_to_010.mp3",
    "url": "https://www.gurmatveechar.com/audios/...",
    "local_path": "/data/audio/SGGS_Katha/Ang_001_to_010.mp3",
    "size_bytes": 15234567,
    "download_date": "2024-01-15T10:30:00Z",
    "volume": "SGGS_Larivaar_Katha",
    "title": "Ang 001 to 010 Katha",
    "ang": "001-010"
  }
]
```

#### Storage Operations

```python
from src.scraper.downloader import GurmatVeecharDownloader

downloader = GurmatVeecharDownloader(output_dir="data/audio")

# Download single file
audio_file = downloader.download_file(file_info, volume_name)

# Download entire volume
audio_files = downloader.download_volume(volume_path, volume_name)

# Access metadata
metadata = downloader.metadata  # List of AudioFile objects
```

### Transcript Storage

#### File Format

Each transcript is stored as a JSON file with the naming convention `{audio_filename}.json`.

```json
{
  "audio_file": "data/audio/SGGS_Katha/Ang_001.mp3",
  "language": "pa",
  "duration": 1845.5,
  "full_text": "Complete transcribed text...",
  "segments": [
    {
      "text": "Segment text here...",
      "start": 0.0,
      "end": 15.5
    },
    {
      "text": "Next segment...",
      "start": 15.5,
      "end": 32.0
    }
  ]
}
```

#### Storage Operations

```python
from src.transcription.groq_whisper import GroqTranscriber, load_transcript

transcriber = GroqTranscriber()

# Transcribe and save
transcript = transcriber.transcribe(
    audio_path="data/audio/file.mp3",
    language="pa",
    save=True  # Saves to TRANSCRIPTS_DIR
)

# Load existing transcript
transcript = load_transcript("file.mp3")
```

---

## Cloud Storage (Cloudflare R2)

### Overview

Cloudflare R2 provides S3-compatible object storage for audio files in production. Benefits include:
- No egress fees
- Global CDN distribution
- S3-compatible API (works with boto3)

### Configuration

#### Environment Variables

```bash
R2_ACCOUNT_ID=your_cloudflare_account_id
R2_ACCESS_KEY_ID=your_r2_access_key
R2_SECRET_ACCESS_KEY=your_r2_secret_key
R2_BUCKET_NAME=katha-audio
```

#### Endpoint Configuration

```python
R2_ENDPOINT = f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com"
```

### Bucket Structure

```
katha-audio/
├── audio/
│   ├── SGGS_Larivaar_Katha/
│   │   ├── Ang_001.mp3
│   │   └── Ang_002.mp3
│   └── Other_Series/
│       └── ...
├── transcripts/
│   └── ...
└── metadata/
    └── index.json
```

### Operations (Planned)

#### Upload Audio

```python
import boto3
from src.config import (
    R2_ENDPOINT, R2_ACCESS_KEY_ID,
    R2_SECRET_ACCESS_KEY, R2_BUCKET_NAME
)

s3_client = boto3.client(
    's3',
    endpoint_url=R2_ENDPOINT,
    aws_access_key_id=R2_ACCESS_KEY_ID,
    aws_secret_access_key=R2_SECRET_ACCESS_KEY
)

# Upload file
s3_client.upload_file(
    'data/audio/file.mp3',
    R2_BUCKET_NAME,
    'audio/volume_name/file.mp3'
)
```

#### Generate Presigned URL (Streaming)

```python
# Generate URL for audio streaming
presigned_url = s3_client.generate_presigned_url(
    'get_object',
    Params={
        'Bucket': R2_BUCKET_NAME,
        'Key': 'audio/volume_name/file.mp3'
    },
    ExpiresIn=3600  # 1 hour
)
```

#### Download File

```python
# Download from R2
s3_client.download_file(
    R2_BUCKET_NAME,
    'audio/volume_name/file.mp3',
    'local_path/file.mp3'
)
```

### Access Patterns

| Pattern | Method | Use Case |
|---------|--------|----------|
| Direct Download | `get_object` | Backend processing |
| Streaming | Presigned URL | Frontend audio player |
| Bulk Upload | `upload_file` | Pipeline ingestion |
| List Contents | `list_objects_v2` | Index building |

---

## Storage Configuration

### Config Module (`src/config.py`)

```python
from pathlib import Path
import os

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
AUDIO_DIR = Path(os.getenv("AUDIO_DIR", DATA_DIR / "audio"))
TRANSCRIPTS_DIR = Path(os.getenv("TRANSCRIPTS_DIR", DATA_DIR / "transcripts"))

# Cloudflare R2
R2_ACCOUNT_ID = os.getenv("R2_ACCOUNT_ID")
R2_ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID")
R2_SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY")
R2_BUCKET_NAME = os.getenv("R2_BUCKET_NAME", "katha-audio")
R2_ENDPOINT = f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com"
```

### Directory Initialization

```python
# Ensure directories exist
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
```

---

## Data Lifecycle

### Audio Files

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ Download │───▶│  Local   │───▶│  Upload  │───▶│   R2     │
│ from web │    │ storage  │    │  to R2   │    │ storage  │
└──────────┘    └──────────┘    └──────────┘    └──────────┘
                     │
                     ▼
              ┌──────────────┐
              │ Transcription │
              │   pipeline    │
              └──────────────┘
```

### Retention Policy

| Data Type | Local Retention | Cloud Retention |
|-----------|-----------------|-----------------|
| Audio (MP3) | Until uploaded | Permanent |
| Transcripts | Permanent | Backup only |
| Metadata | Permanent | Synced |

### Cleanup Strategy

```python
# Remove local audio after successful R2 upload
def cleanup_local_audio(audio_file):
    # Verify R2 upload
    if verify_r2_upload(audio_file.filename):
        # Remove local file
        Path(audio_file.local_path).unlink()
        # Update metadata
        update_metadata_location(audio_file, "r2")
```

---

## Backup Strategy

### Local Backups

```bash
# Backup transcripts (small, valuable data)
tar -czf transcripts_backup.tar.gz data/transcripts/

# Backup metadata
cp data/audio/metadata.json backups/metadata_$(date +%Y%m%d).json
```

### Cloud Backups

- R2 bucket versioning enabled
- Cross-region replication (optional)
- Periodic metadata exports

---

## Performance Optimization

### Local Storage

1. **SSD Storage** - Use SSD for audio processing
2. **Parallel Downloads** - Multiple concurrent downloads
3. **Streaming Writes** - Stream large files to disk

### Cloud Storage

1. **Multipart Upload** - For files > 100MB
2. **Connection Pooling** - Reuse boto3 clients
3. **Regional Selection** - Choose closest R2 region

### Caching

```python
# Example: LRU cache for transcript loading
from functools import lru_cache

@lru_cache(maxsize=100)
def load_transcript_cached(audio_filename):
    return load_transcript(audio_filename)
```

---

## Security

### Local Storage
- Data directory excluded from git (`.gitignore`)
- File permissions: 640 for files, 750 for directories

### Cloud Storage
- IAM credentials with minimal permissions
- Bucket policy restricting public access
- HTTPS-only access

### Credentials Management

```bash
# .env file (never committed)
R2_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
R2_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
```

### Recommended R2 Permissions

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::katha-audio",
        "arn:aws:s3:::katha-audio/*"
      ]
    }
  ]
}
```
