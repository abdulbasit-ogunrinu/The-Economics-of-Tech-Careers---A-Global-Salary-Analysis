"""Download the Stack Overflow Developer Survey 2026 public data files.

The files in the GitHub archive are Git LFS pointers. The media.githubusercontent.com
endpoint serves the real CSV payloads, so we fetch from there and verify the
expected byte sizes from the LFS pointers.

Usage: python scripts/download_data.py
"""

from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

FILES = {
    "survey_results_public_2026.csv": (
        "https://media.githubusercontent.com/media/StackExchange/Survey/main/"
        "packages/archive/2026/survey_results_public.csv",
        122_407_316,
    ),
    "survey_results_schema_2026.csv": (
        "https://media.githubusercontent.com/media/StackExchange/Survey/main/"
        "packages/archive/2026/survey_results_schema.csv",
        93_937,
    ),
}

CHUNK = 1 << 20


def download(url: str, path: Path, expected_size: int) -> None:
    if path.exists() and path.stat().st_size == expected_size:
        print(f"OK       {path.name} ({expected_size:,} bytes, already present)")
        return

    print(f"Fetching {path.name} ({expected_size:,} bytes) ...")
    path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=(30, 120)) as response:
        response.raise_for_status()
        with path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=CHUNK):
                if chunk:
                    handle.write(chunk)

    actual = path.stat().st_size
    if actual != expected_size:
        raise RuntimeError(f"{path.name}: expected {expected_size:,} bytes, got {actual:,}")
    print(f"Saved    {path.name} ({actual:,} bytes)")


def main() -> None:
    for name, (url, size) in FILES.items():
        download(url, RAW / name, size)


if __name__ == "__main__":
    main()
