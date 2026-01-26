# Step 6: Audio Storage (Cloudflare R2)

## Overview

Store audio chunks in Cloudflare R2 for streaming playback with zero egress fees.

## Why Cloudflare R2?

| Provider | Storage | Egress (Bandwidth) | 
|----------|---------|-------------------|
| **Cloudflare R2** | $0.015/GB/month | **$0 (FREE!)** |
| AWS S3 | $0.023/GB/month | $0.09/GB |

For audio streaming, R2 saves **~99%** on bandwidth costs.

## Cost Estimate (POC)

- 10 recordings × 30MB = 300MB storage
- Unlimited streaming/playback
- **Total: ~$0.005/month**

## Implementation

### File: `src/storage/r2_client.py`

### Key Classes

```python
class R2AudioStorage:
    def __init__(account_id: str, access_key: str, secret_key: str)
    def upload_audio(local_path: Path, key: str) -> str  # Returns URL
    def get_signed_url(key: str, expires_in: int) -> str
    def delete_audio(key: str) -> bool
```

## Configuration

```env
# .env
R2_ACCOUNT_ID=your_cloudflare_account_id
R2_ACCESS_KEY_ID=your_r2_access_key_id
R2_SECRET_ACCESS_KEY=your_r2_secret_access_key
R2_BUCKET_NAME=katha-audio
```

## Usage

```python
from src.storage.r2_client import R2AudioStorage

storage = R2AudioStorage()

# Upload audio
url = storage.upload_audio("data/audio/katha.mp3", "katha/volume1/001.mp3")

# Get signed URL for playback
playback_url = storage.get_signed_url("katha/volume1/001.mp3", expires_in=3600)
```

## Audio Organization in R2

```
katha-audio/
├── raw/                    # Original full MP3s
│   └── volume1/
│       └── 001.mp3
└── chunks/                 # Extracted segments (future)
    └── volume1/
        ├── chunk_001.mp3
        └── chunk_002.mp3
```

## Streaming Support

- R2 supports HTTP Range requests
- Frontend can seek to specific timestamps
- No need to pre-slice audio files
