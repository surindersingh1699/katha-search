"""MP3 downloader for gurmatveechar.com katha files."""

import re
import json
import time
from pathlib import Path
from typing import Optional
from urllib.parse import unquote, urljoin
from dataclasses import dataclass, asdict

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

from src.config import AUDIO_DIR


@dataclass
class AudioFile:
    """Metadata for a downloaded audio file."""
    filename: str
    url: str
    local_path: str
    size_bytes: int
    download_date: str
    volume: str
    title: str
    ang: Optional[str] = None


class GurmatVeecharDownloader:
    """Download MP3 files from gurmatveechar.com."""

    BASE_URL = "https://www.gurmatveechar.com"
    AUDIO_BASE = f"{BASE_URL}/audios"

    def __init__(self, output_dir: Optional[Path] = None):
        self.output_dir = output_dir or AUDIO_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_file = self.output_dir / "metadata.json"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Referer": self.BASE_URL,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })
        self._load_metadata()

    def _load_metadata(self):
        """Load existing metadata from file."""
        if self.metadata_file.exists():
            with open(self.metadata_file) as f:
                data = json.load(f)
                self.downloaded_files = {item["filename"]: AudioFile(**item) for item in data}
        else:
            self.downloaded_files = {}

    def _save_metadata(self):
        """Save metadata to file."""
        with open(self.metadata_file, "w") as f:
            json.dump([asdict(af) for af in self.downloaded_files.values()], f, indent=2)

    def list_volumes(self, katha_path: str) -> list[dict]:
        """List available volumes for a katha series.

        Args:
            katha_path: Path like /Katha/01_Puratan_Katha/Sant_Gurbachan_Singh_(Bhindran_wale)/Guru_Granth_Sahib_Larivaar_Katha

        Returns:
            List of volume info dicts with 'name' and 'path' keys.
        """
        url = f"{self.BASE_URL}/audio.php?q=f&f={katha_path}"
        response = self.session.get(url)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        volumes = []

        # Find all folder links (volumes)
        for link in soup.find_all("a", href=True):
            href = link["href"]
            if "audio.php?q=f&f=" in href and "Volume" in href:
                # Extract volume name from link text
                volume_name = link.get_text(strip=True)
                # Extract path from href
                path_match = re.search(r"f=([^&]+)", href)
                if path_match:
                    volume_path = unquote(path_match.group(1))
                    volumes.append({
                        "name": volume_name,
                        "path": volume_path
                    })

        return volumes

    def list_files(self, volume_path: str) -> list[dict]:
        """List MP3 files in a volume.

        Args:
            volume_path: Full path to the volume directory.

        Returns:
            List of file info dicts with 'filename', 'url', 'title', 'ang' keys.
        """
        url = f"{self.BASE_URL}/audio.php?q=f&f={volume_path}"
        response = self.session.get(url)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        files = []

        # Find all MP3 file links
        for link in soup.find_all("a", href=True):
            href = link["href"]
            if href.endswith(".mp3"):
                filename = href.split("/")[-1]
                # Clean up filename for parsing
                clean_name = unquote(filename)

                # Extract Ang number if present
                ang_match = re.search(r"Ang[.\s-]*(\d+)", clean_name, re.IGNORECASE)
                ang = ang_match.group(1) if ang_match else None

                # Extract title (usually between speaker name and Ang)
                title_match = re.search(r"--([^-]+)--Ang", clean_name)
                title = title_match.group(1).replace(".", " ").strip() if title_match else clean_name

                files.append({
                    "filename": clean_name,
                    "url": urljoin(self.BASE_URL, href),
                    "title": title,
                    "ang": ang
                })

        return files

    def download_file(
        self,
        file_info: dict,
        volume_name: str,
        force: bool = False
    ) -> Optional[AudioFile]:
        """Download a single MP3 file.

        Args:
            file_info: Dict with 'filename', 'url', 'title', 'ang' keys.
            volume_name: Name of the volume for metadata.
            force: If True, re-download even if file exists.

        Returns:
            AudioFile metadata or None if skipped/failed.
        """
        filename = file_info["filename"]

        # Check if already downloaded
        if not force and filename in self.downloaded_files:
            print(f"Skipping {filename} (already downloaded)")
            return self.downloaded_files[filename]

        local_path = self.output_dir / filename

        # Stream download with progress bar
        try:
            response = self.session.get(file_info["url"], stream=True)
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))

            with open(local_path, "wb") as f:
                with tqdm(
                    total=total_size,
                    unit="B",
                    unit_scale=True,
                    desc=filename[:40],
                    leave=False
                ) as pbar:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                        pbar.update(len(chunk))

            # Create metadata
            audio_file = AudioFile(
                filename=filename,
                url=file_info["url"],
                local_path=str(local_path),
                size_bytes=total_size,
                download_date=time.strftime("%Y-%m-%d %H:%M:%S"),
                volume=volume_name,
                title=file_info["title"],
                ang=file_info.get("ang")
            )

            # Save metadata
            self.downloaded_files[filename] = audio_file
            self._save_metadata()

            return audio_file

        except Exception as e:
            print(f"Error downloading {filename}: {e}")
            if local_path.exists():
                local_path.unlink()
            return None

    def download_volume(
        self,
        volume_path: str,
        volume_name: str,
        limit: Optional[int] = None,
        force: bool = False
    ) -> list[AudioFile]:
        """Download all files from a volume.

        Args:
            volume_path: Full path to the volume.
            volume_name: Name for metadata.
            limit: Max number of files to download.
            force: Re-download existing files.

        Returns:
            List of downloaded AudioFile objects.
        """
        files = self.list_files(volume_path)

        if limit:
            files = files[:limit]

        print(f"Downloading {len(files)} files from {volume_name}...")

        downloaded = []
        for file_info in tqdm(files, desc="Downloading"):
            result = self.download_file(file_info, volume_name, force)
            if result:
                downloaded.append(result)
            # Be nice to the server
            time.sleep(0.5)

        return downloaded


def download_sample_katha(limit: int = 3) -> list[AudioFile]:
    """Download a sample of katha files for testing.

    Args:
        limit: Number of files to download.

    Returns:
        List of downloaded AudioFile objects.
    """
    downloader = GurmatVeecharDownloader()

    # Sant Gurbachan Singh Bhindranwale - Guru Granth Sahib Larivaar Katha
    katha_path = "/Katha/01_Puratan_Katha/Sant_Gurbachan_Singh_(Bhindran_wale)/Guru_Granth_Sahib_Larivaar_Katha"

    # Get first volume
    volumes = downloader.list_volumes(katha_path)
    if not volumes:
        raise ValueError("No volumes found")

    first_volume = volumes[0]
    print(f"Using volume: {first_volume['name']}")

    # Download files
    return downloader.download_volume(
        volume_path=first_volume["path"],
        volume_name=first_volume["name"],
        limit=limit
    )


if __name__ == "__main__":
    # Test download
    files = download_sample_katha(limit=2)
    print(f"\nDownloaded {len(files)} files:")
    for f in files:
        print(f"  - {f.filename} ({f.size_bytes / 1024 / 1024:.1f} MB)")
