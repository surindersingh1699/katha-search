"""Cloudflare R2 storage client for audio files."""

from pathlib import Path
from typing import Optional
from datetime import datetime, timedelta

import boto3
from botocore.config import Config

from src.config import (
    R2_ACCOUNT_ID,
    R2_ACCESS_KEY_ID,
    R2_SECRET_ACCESS_KEY,
    R2_BUCKET_NAME,
    R2_ENDPOINT
)


class R2AudioStorage:
    """Cloudflare R2 storage for katha audio files.

    R2 is S3-compatible, so we use boto3 with custom endpoint.
    Zero egress fees make it ideal for audio streaming.
    """

    def __init__(
        self,
        account_id: Optional[str] = None,
        access_key_id: Optional[str] = None,
        secret_access_key: Optional[str] = None,
        bucket_name: Optional[str] = None
    ):
        self.account_id = account_id or R2_ACCOUNT_ID
        self.access_key_id = access_key_id or R2_ACCESS_KEY_ID
        self.secret_access_key = secret_access_key or R2_SECRET_ACCESS_KEY
        self.bucket_name = bucket_name or R2_BUCKET_NAME

        if not all([self.account_id, self.access_key_id, self.secret_access_key]):
            raise ValueError(
                "R2 credentials not configured. "
                "Please set R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, and R2_SECRET_ACCESS_KEY in .env"
            )

        self.endpoint = f"https://{self.account_id}.r2.cloudflarestorage.com"

        # Initialize S3 client for R2
        self.client = boto3.client(
            "s3",
            endpoint_url=self.endpoint,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_access_key,
            config=Config(
                signature_version="s3v4",
                retries={"max_attempts": 3}
            )
        )

        # Ensure bucket exists
        self._ensure_bucket()

    def _ensure_bucket(self):
        """Create bucket if it doesn't exist."""
        try:
            self.client.head_bucket(Bucket=self.bucket_name)
        except self.client.exceptions.ClientError:
            print(f"Creating R2 bucket: {self.bucket_name}")
            self.client.create_bucket(Bucket=self.bucket_name)

    def upload_audio(
        self,
        local_path: str | Path,
        key: Optional[str] = None,
        content_type: str = "audio/mpeg"
    ) -> str:
        """Upload an audio file to R2.

        Args:
            local_path: Path to the local audio file.
            key: Object key in R2 (defaults to filename).
            content_type: MIME type (default: audio/mpeg for MP3).

        Returns:
            The object key in R2.
        """
        local_path = Path(local_path)

        if not local_path.exists():
            raise FileNotFoundError(f"Audio file not found: {local_path}")

        # Use filename as key if not specified
        if key is None:
            key = f"audio/{local_path.name}"

        print(f"Uploading {local_path.name} to R2...")

        self.client.upload_file(
            str(local_path),
            self.bucket_name,
            key,
            ExtraArgs={
                "ContentType": content_type,
                "CacheControl": "public, max-age=31536000"  # 1 year cache
            }
        )

        print(f"Uploaded to: {key}")
        return key

    def upload_audio_bytes(
        self,
        data: bytes,
        key: str,
        content_type: str = "audio/mpeg"
    ) -> str:
        """Upload audio data from bytes.

        Args:
            data: Audio file bytes.
            key: Object key in R2.
            content_type: MIME type.

        Returns:
            The object key in R2.
        """
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=data,
            ContentType=content_type,
            CacheControl="public, max-age=31536000"
        )

        return key

    def get_public_url(self, key: str) -> str:
        """Get the public URL for an object.

        Note: Requires bucket to have public access enabled.
        For private buckets, use get_signed_url instead.

        Args:
            key: Object key in R2.

        Returns:
            Public URL string.
        """
        # R2 public URL format (requires custom domain or R2.dev subdomain)
        return f"https://{self.bucket_name}.{self.account_id}.r2.dev/{key}"

    def get_signed_url(
        self,
        key: str,
        expires_in: int = 3600
    ) -> str:
        """Generate a presigned URL for temporary access.

        Args:
            key: Object key in R2.
            expires_in: URL validity in seconds (default: 1 hour).

        Returns:
            Presigned URL string.
        """
        url = self.client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": key
            },
            ExpiresIn=expires_in
        )

        return url

    def delete_audio(self, key: str) -> bool:
        """Delete an audio file from R2.

        Args:
            key: Object key to delete.

        Returns:
            True if deleted successfully.
        """
        try:
            self.client.delete_object(
                Bucket=self.bucket_name,
                Key=key
            )
            return True
        except Exception as e:
            print(f"Error deleting {key}: {e}")
            return False

    def list_audio_files(self, prefix: str = "audio/") -> list[dict]:
        """List audio files in the bucket.

        Args:
            prefix: Key prefix to filter (default: "audio/").

        Returns:
            List of dicts with 'key', 'size', 'last_modified'.
        """
        response = self.client.list_objects_v2(
            Bucket=self.bucket_name,
            Prefix=prefix
        )

        files = []
        for obj in response.get("Contents", []):
            files.append({
                "key": obj["Key"],
                "size": obj["Size"],
                "last_modified": obj["LastModified"].isoformat()
            })

        return files

    def file_exists(self, key: str) -> bool:
        """Check if a file exists in R2.

        Args:
            key: Object key to check.

        Returns:
            True if file exists.
        """
        try:
            self.client.head_object(Bucket=self.bucket_name, Key=key)
            return True
        except self.client.exceptions.ClientError:
            return False

    def get_file_info(self, key: str) -> Optional[dict]:
        """Get metadata for a file.

        Args:
            key: Object key.

        Returns:
            Dict with file info or None if not found.
        """
        try:
            response = self.client.head_object(
                Bucket=self.bucket_name,
                Key=key
            )
            return {
                "key": key,
                "size": response["ContentLength"],
                "content_type": response["ContentType"],
                "last_modified": response["LastModified"].isoformat(),
                "etag": response["ETag"]
            }
        except self.client.exceptions.ClientError:
            return None


def upload_katha_files(
    audio_dir: str | Path,
    storage: Optional[R2AudioStorage] = None
) -> dict[str, str]:
    """Upload all audio files from a directory to R2.

    Args:
        audio_dir: Directory containing audio files.
        storage: Optional R2AudioStorage instance.

    Returns:
        Dict mapping local filename to R2 key.
    """
    audio_dir = Path(audio_dir)
    storage = storage or R2AudioStorage()

    uploaded = {}

    for audio_file in audio_dir.glob("*.mp3"):
        key = storage.upload_audio(audio_file)
        uploaded[audio_file.name] = key

    return uploaded


if __name__ == "__main__":
    import sys

    # Test R2 connection
    try:
        storage = R2AudioStorage()
        print("R2 connection successful!")

        # List files
        files = storage.list_audio_files()
        print(f"\nFiles in bucket: {len(files)}")
        for f in files[:5]:
            print(f"  - {f['key']} ({f['size'] / 1024 / 1024:.1f} MB)")

        # Test upload if file provided
        if len(sys.argv) > 1:
            audio_path = sys.argv[1]
            key = storage.upload_audio(audio_path)
            url = storage.get_signed_url(key)
            print(f"\nUploaded: {key}")
            print(f"URL: {url}")

    except ValueError as e:
        print(f"Configuration error: {e}")
        print("\nMake sure to set these in .env:")
        print("  R2_ACCOUNT_ID")
        print("  R2_ACCESS_KEY_ID")
        print("  R2_SECRET_ACCESS_KEY")
