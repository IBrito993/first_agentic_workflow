"""
Upload local image files to fal.ai CDN and return public URLs.

Usage:
    python tools/upload_images.py path/to/image1.webp path/to/image2.jpg
"""
from __future__ import annotations
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import fal_client


def upload_images(paths: list[str]) -> list[str]:
    """Upload local image files to fal.ai CDN. Returns list of CDN URLs."""
    fal_client.api_key = os.environ["FAL_KEY"]
    urls: list[str] = []
    for path in paths:
        print(f"  Uploading {Path(path).name}...", flush=True)
        url = fal_client.upload_file(path)
        print(f"  -> {url}", flush=True)
        urls.append(url)
    return urls


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tools/upload_images.py <image1> [image2 ...]")
        sys.exit(1)
    result = upload_images(sys.argv[1:])
    print("\nUploaded URLs:")
    for url in result:
        print(f"  {url}")
