import sys

import psycopg
import requests

from .config import settings
from .extract import CACHE, extract
from .load import publish
from .validate import validate


def main():
    config = settings()
    with requests.Session() as session:
        manifest, frames = extract(config, session)
    batch = validate(frames, config.resources)
    batch.rejected.to_csv(CACHE / "rejections.csv", index=False)
    print(batch.counts)
    with psycopg.connect(config.database_url) as connection:
        publish(connection, batch, manifest)
    print("Published iZEV snapshot")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(f"Refresh failed: {error}")
