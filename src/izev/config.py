import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Resource:
    name: str
    id: str
    columns: tuple[str, ...]
    date_format: str


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    dataset: str
    resources: tuple[Resource, ...]


def settings():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise ValueError("Set DATABASE_URL to a PostgreSQL connection URI")
    source = tomllib.loads((ROOT / "source.toml").read_text("utf8"))
    resources = tuple(Resource(r["name"], r["id"], tuple(r["columns"]), r["date_format"])
                      for r in source.get("resource", []))
    return Settings(url, source["dataset"], resources)
