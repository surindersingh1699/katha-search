# Step 1: Audio Scraper

## Overview

The scraper module downloads MP3 katha files from gurmatveechar.com.

## Data Source

- **Website**: https://www.gurmatveechar.com
- **Content**: Sant Gurbachan Singh (Bhindran wale) - Guru Granth Sahib Larivaar Katha
- **Format**: MP3 files, ~30 mins each
- **Structure**: Organized by volumes (e.g., Volume_01_Ang_0001-0070)

## URL Patterns

```
# Directory listing
https://www.gurmatveechar.com/audio.php?q=f&f=/Katha/01_Puratan_Katha/...

# Direct audio file
https://www.gurmatveechar.com/audios/Katha/01_Puratan_Katha/.../filename.mp3
```

## Implementation

### File: `src/scraper/downloader.py`

### Key Classes

```python
@dataclass
class AudioFile:
    filename: str
    url: str
    local_path: str
    size_bytes: int
    download_date: str
    volume: str
    title: str
    ang: Optional[str] = None

class GurmatVeecharDownloader:
    def list_volumes(katha_path: str) -> list[dict]
    def list_files(volume_path: str) -> list[dict]
    def download_file(file_info: dict, volume_name: str) -> AudioFile
    def download_volume(volume_path: str, limit: int) -> list[AudioFile]
```

## Usage

```python
from src.scraper.downloader import download_sample_katha

# Download 3 sample files for testing
files = download_sample_katha(limit=3)
```

## Output

- Downloaded MP3s saved to `data/audio/`
- Metadata saved to `data/audio/metadata.json`

## Error Handling

- Retry logic for failed downloads
- Rate limiting (0.5s delay between files)
- Skip already downloaded files
