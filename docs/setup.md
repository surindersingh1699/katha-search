# Setup and Installation Guide

## Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- Git
- FFmpeg (for audio processing)

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/katha-search.git
cd katha-search
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Linux/macOS)
source venv/bin/activate

# Activate (Windows)
.\venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit with your API keys
nano .env  # or use your preferred editor
```

### 5. Initialize Data Directories

```bash
mkdir -p data/audio data/transcripts
```

### 6. Run the Application

```bash
# Start the API server
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

---

## Detailed Installation

### System Dependencies

#### macOS

```bash
# Install Homebrew if not installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install python@3.11 ffmpeg
```

#### Ubuntu/Debian

```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip ffmpeg
```

#### Windows

1. Download Python 3.11+ from [python.org](https://www.python.org/downloads/)
2. Download FFmpeg from [ffmpeg.org](https://ffmpeg.org/download.html)
3. Add both to your PATH

---

### Python Dependencies

The project uses the following main dependencies:

| Package | Version | Purpose |
|---------|---------|---------|
| fastapi | 0.115.0 | Web framework |
| uvicorn | 0.30.0 | ASGI server |
| groq | 0.9.0 | Whisper transcription |
| pinecone-client | 5.0.0 | Vector database |
| sentence-transformers | 3.0.0 | Text embeddings |
| boto3 | 1.35.0 | Cloudflare R2 storage |
| beautifulsoup4 | 4.12.0 | Web scraping |
| rapidfuzz | 3.9.0 | Fuzzy matching |
| pydub | 0.25.1 | Audio processing |

Install all dependencies:

```bash
pip install -r requirements.txt
```

---

## Environment Configuration

### Required Environment Variables

Create a `.env` file in the project root:

```bash
# Transcription (Required)
GROQ_API_KEY=your_groq_api_key

# Vector Database (Required for search)
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=katha-search

# Cloud Storage (Optional - for production)
R2_ACCOUNT_ID=your_cloudflare_account_id
R2_ACCESS_KEY_ID=your_r2_access_key
R2_SECRET_ACCESS_KEY=your_r2_secret_key
R2_BUCKET_NAME=katha-audio

# Local Paths (Optional - defaults provided)
DATA_DIR=./data
AUDIO_DIR=./data/audio
TRANSCRIPTS_DIR=./data/transcripts
```

### Getting API Keys

#### Groq API Key

1. Go to [console.groq.com](https://console.groq.com)
2. Sign up or log in
3. Navigate to API Keys
4. Create a new API key
5. Copy and save securely

#### Pinecone API Key

1. Go to [pinecone.io](https://www.pinecone.io)
2. Sign up for a free account
3. Create a new project
4. Navigate to API Keys
5. Copy the API key

#### Cloudflare R2 (Optional)

1. Go to [Cloudflare Dashboard](https://dash.cloudflare.com)
2. Navigate to R2 Object Storage
3. Create a new bucket
4. Generate R2 API tokens
5. Note the Account ID, Access Key ID, and Secret Access Key

---

## Database Setup

### Pinecone Index Creation

```python
from pinecone import Pinecone, ServerlessSpec

# Initialize client
pc = Pinecone(api_key="your_api_key")

# Create index (run once)
pc.create_index(
    name="katha-search",
    dimension=768,
    metric="cosine",
    spec=ServerlessSpec(
        cloud="aws",
        region="us-east-1"
    )
)
```

Or using the CLI:

```bash
python -c "
from pinecone import Pinecone, ServerlessSpec
import os
from dotenv import load_dotenv

load_dotenv()
pc = Pinecone(api_key=os.getenv('PINECONE_API_KEY'))

if 'katha-search' not in pc.list_indexes().names():
    pc.create_index(
        name='katha-search',
        dimension=768,
        metric='cosine',
        spec=ServerlessSpec(cloud='aws', region='us-east-1')
    )
    print('Index created successfully')
else:
    print('Index already exists')
"
```

---

## Running the Application

### Development Mode

```bash
# With auto-reload
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode

```bash
# Without reload, with multiple workers
uvicorn src.api:app --host 0.0.0.0 --port 8000 --workers 4
```

### Using Docker (Optional)

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Run application
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
# Build and run
docker build -t katha-search .
docker run -p 8000:8000 --env-file .env katha-search
```

---

## Testing the Installation

### 1. Test API Server

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy"}
```

### 2. Test Transcription

```python
from src.transcription.groq_whisper import GroqTranscriber

transcriber = GroqTranscriber()
# If no errors, transcription is configured correctly
print("Transcription module initialized successfully")
```

### 3. Test Gurbani Detection

```python
from src.gurbani.detector import HybridGurbaniDetector

detector = HybridGurbaniDetector()
match = detector.detect("Waheguru Ji Ka Khalsa Waheguru Ji Ki Fateh")
print(f"Detection working: {match is not None}")
```

### 4. Test Downloader

```python
from src.scraper.downloader import GurmatVeecharDownloader

downloader = GurmatVeecharDownloader()
volumes = downloader.list_volumes("/Katha/01_Puratan_Katha/Sant_Gurbachan_Singh_(Bhindran_wale)")
print(f"Found {len(volumes)} volumes")
```

---

## Project Structure

After setup, your project should look like:

```
katha-search/
├── .env                    # Your environment variables (not in git)
├── .env.example            # Template for environment variables
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── data/
│   ├── audio/              # Downloaded audio files
│   │   └── metadata.json   # Audio metadata index
│   └── transcripts/        # Transcription JSON files
├── docs/                   # Documentation
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── api/
│   ├── database/
│   ├── gurbani/
│   ├── processing/
│   ├── scraper/
│   ├── storage/
│   └── transcription/
└── tests/                  # Test files
```

---

## Common Issues

### Issue: ModuleNotFoundError

```bash
# Ensure you're in the virtual environment
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: Groq API Rate Limits

The free tier has rate limits. Consider:
- Adding delays between requests
- Upgrading to a paid plan for production

### Issue: Pinecone Index Not Found

```python
# Check if index exists
from pinecone import Pinecone
pc = Pinecone(api_key="your_key")
print(pc.list_indexes().names())
```

### Issue: FFmpeg Not Found

```bash
# macOS
brew install ffmpeg

# Ubuntu
sudo apt install ffmpeg

# Verify installation
ffmpeg -version
```

---

## Development Tools

### Code Formatting

```bash
# Install development dependencies
pip install black isort

# Format code
black src/
isort src/
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src
```

### Type Checking

```bash
pip install mypy
mypy src/
```

---

## Next Steps

1. **Download Sample Data**: Use the downloader to fetch sample Katha
2. **Transcribe Audio**: Process downloaded audio files
3. **Index Content**: Build the vector search index
4. **Test Search**: Query the API for results

See the [Pipeline Documentation](pipeline.md) for detailed workflow instructions.
