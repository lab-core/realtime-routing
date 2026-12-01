"""Download the road polylines used by the viewer to draw vehicles along streets.

The file is about 900 MB uncompressed, so it is not stored in the repository: it is
published as a compressed asset of a GitHub release. It is optional; without it the
viewer draws straight lines between stops.

Usage:
    python -m src.utilities.download_polylines
"""

from __future__ import annotations

import gzip
import hashlib
import os
import shutil
import tempfile
import urllib.request

from src.utilities.paths import REAL_INSTANCES_FOLDER

# Each season release of the template has the file, so "latest" never changes.
URL = (
    "https://github.com/lab-core/realtime-routing/releases/latest/download/"
    "polylines.json.gz"
)
SHA256 = "0b8e908dae72b3507171b19ad95cfbc53eb348086651fce719a76f105d7b8074"
TARGET = os.path.join(REAL_INSTANCES_FOLDER, "polylines.json")


def sha256(path: str) -> str:
    """Return the SHA-256 hex digest of a file.

    Args:
        path: The file to hash.

    Returns:
        The hex digest.
    """
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    """Download, decompress and verify polylines.json, unless it is already there.

    Raises:
        RuntimeError: If the downloaded file does not have the expected checksum.
    """
    if os.path.isfile(TARGET) and sha256(TARGET) == SHA256:
        print(f"{TARGET} is already up to date.")
        return
    print(f"Downloading {URL} (about 50 MB)...")
    fd, tmp = tempfile.mkstemp(dir=REAL_INSTANCES_FOLDER, suffix=".part")
    try:
        with urllib.request.urlopen(URL) as response:
            with gzip.GzipFile(fileobj=response) as src, os.fdopen(fd, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
        if sha256(tmp) != SHA256:
            raise RuntimeError("Checksum mismatch: the download is corrupted, retry.")
        os.replace(tmp, TARGET)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print(f"Saved {TARGET}.")


if __name__ == "__main__":
    main()
