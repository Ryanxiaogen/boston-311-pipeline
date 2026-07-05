"""Download raw 311 Service Request CSVs from Analyze Boston.

Each year of the dataset is published as a separate CKAN resource. The
underlying CSV file lives behind a rotating temp filename, so rather than
hardcoding a download link (which goes stale whenever Analyze Boston
re-exports the resource), we ask the CKAN `resource_show` API for the
resource's current `url` field and stream that down.
"""
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import CKAN_RESOURCE_SHOW, DATA_RAW_DIR, RAW_CSV_PATTERN, YEARLY_RESOURCE_IDS

REQUEST_TIMEOUT_SECONDS = 30


def resolve_download_url(resource_id: str) -> str:
    """Look up the current CSV download URL for a CKAN resource id."""
    resp = requests.get(
        CKAN_RESOURCE_SHOW, params={"id": resource_id}, timeout=REQUEST_TIMEOUT_SECONDS
    )
    resp.raise_for_status()
    payload = resp.json()
    if not payload.get("success"):
        raise RuntimeError(f"CKAN resource_show failed for {resource_id}: {payload}")
    return payload["result"]["url"]


def download_year(year: int, resource_id: str, force: bool = False) -> Path:
    """Download one year's CSV to data/raw/, skipping if already present."""
    dest = DATA_RAW_DIR / RAW_CSV_PATTERN.format(year=year)
    if dest.exists() and not force:
        print(f"[skip] {dest.name} already exists")
        return dest

    url = resolve_download_url(resource_id)
    print(f"[download] {year}: {url}")
    with requests.get(url, stream=True, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
        resp.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_dest = dest.with_suffix(".csv.part")
        with open(tmp_dest, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                f.write(chunk)
        tmp_dest.rename(dest)
    print(f"[done] {dest.name} ({dest.stat().st_size / 1_000_000:.1f} MB)")
    return dest


def main(force: bool = False) -> None:
    for year, resource_id in YEARLY_RESOURCE_IDS.items():
        download_year(year, resource_id, force=force)


if __name__ == "__main__":
    main(force="--force" in sys.argv)
