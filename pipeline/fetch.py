"""Download the raw sources and record exactly what came back.

Nothing downstream is allowed to touch the network: `make data` writes files
into data/raw and a manifest with size and sha256, and every later step reads
only those files. That is what makes the pipeline reproducible a year later
when a source has been revised.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .config import EMBER_URL, OWID_SOLAR_URL, RAW, WORLD_BANK

UA = {"User-Agent": "egypt-power-transition/1.0 (reproducible analysis)"}


def _get(url: str, timeout: int = 90, attempts: int = 4) -> bytes:
    """GET with retries. The World Bank API returns 502s often enough to matter."""
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:                      # noqa: BLE001 - retried, then raised
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"failed after {attempts} attempts: {url} ({last})")


def _download(url: str, dest: Path, timeout: int = 90) -> dict:
    payload = _get(url, timeout)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(payload)
    return {
        "url": url,
        "path": str(dest.relative_to(RAW.parent.parent)),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def fetch_world_bank(code: str, dest: Path, timeout: int = 60) -> dict:
    url = (f"https://api.worldbank.org/v2/country/EGY/indicator/{code}"
           f"?format=json&per_page=100")
    raw = _get(url, timeout)
    data = json.loads(raw)
    if not isinstance(data, list) or len(data) < 2 or data[1] is None:
        raise RuntimeError(f"World Bank returned no rows for {code}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    return {
        "url": url,
        "path": str(dest.relative_to(RAW.parent.parent)),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "indicator": code,
        "rows": len(data[1]),
    }


def fetch_all() -> dict:
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sources": []}

    print("Ember yearly generation (global, filtered to Egypt later)")
    manifest["sources"].append(_download(EMBER_URL, RAW / "ember_generation_yearly_global.csv"))

    print("OWID installed solar PV capacity")
    manifest["sources"].append(_download(OWID_SOLAR_URL, RAW / "owid_installed_solar_pv_capacity.csv"))

    for code, name in WORLD_BANK.items():
        print(f"World Bank {code} ({name})")
        manifest["sources"].append(fetch_world_bank(code, RAW / f"worldbank_{code}.json"))

    (RAW / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total = sum(s["bytes"] for s in manifest["sources"])
    print(f"\n{len(manifest['sources'])} files, {total / 1e6:.1f} MB, manifest at data/raw/manifest.json")
    return manifest


def verify_manifest() -> list[str]:
    """Re-check every recorded sha256. Returns a list of problems."""
    path = RAW / "manifest.json"
    if not path.exists():
        return ["data/raw/manifest.json is missing: run `make data`"]
    manifest = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    for source in manifest["sources"]:
        target = RAW.parent.parent / source["path"]
        if not target.exists():
            problems.append(f"missing file: {source['path']}")
            continue
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest != source["sha256"]:
            problems.append(f"sha256 mismatch (source revised?): {source['path']}")
    return problems


if __name__ == "__main__":
    fetch_all()
    sys.exit(0)
