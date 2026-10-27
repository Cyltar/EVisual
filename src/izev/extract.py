import hashlib
import json
import tempfile
from datetime import datetime, UTC
from pathlib import Path

import pandas as pd
import requests

from .config import ROOT

CACHE = ROOT / ".local"
API = "https://open.canada.ca/data/api/3/action/package_show"


def fetch(session, url):
    for attempt in range(3):
        try:
            response = session.get(url, timeout=60)
            response.raise_for_status()
            return response
        except requests.RequestException as error:
            if attempt == 2 or (error.response is not None and
                                error.response.status_code not in (408, 429, 500, 502, 503, 504)):
                raise


def profile(path, resource):
    frame = pd.read_csv(path, dtype=str, keep_default_na=False, skip_blank_lines=False,
                        usecols=list(resource.columns))[list(resource.columns)]
    dates = pd.to_datetime(frame.iloc[:, 0], format=resource.date_format, errors="coerce")
    print(resource.name, len(frame), dates.min(), dates.max())
    for series in [dates.dt.to_period("M"), *[frame.iloc[:, i] for i in (1, 5, 3)]]:
        print(series.value_counts(dropna=False).sort_index().to_string())
    return frame


def extract(config, session):
    catalogue = fetch(session, f"{API}?id={config.dataset}").json()
    urls = {r["id"]: r["url"] for r in catalogue["result"]["resources"]}
    CACHE.mkdir(exist_ok=True)
    manifest, frames = [], []
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        for resource in config.resources:
            try:
                url = urls[resource.id]
                content = fetch(session, url).content
                digest = hashlib.sha256(content).hexdigest()
                path = Path(tmp) / (digest + ".csv")
                path.write_bytes(content)
                frame = profile(path, resource)
                path.replace(CACHE / path.name)
                frames.append(frame)
                manifest.append(dict(resource_id=resource.id, url=url, sha256=digest,
                                     retrieved=datetime.now(UTC).isoformat(), rows=len(frame)))
            except Exception as error:
                raise RuntimeError(f"{resource.name}: {error}") from error
    (CACHE / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest, frames
