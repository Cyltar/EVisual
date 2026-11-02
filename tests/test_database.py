import json
import os
from uuid import uuid4

import psycopg
import pytest

from izev.config import ROOT, settings
from izev.extract import CACHE, profile
from izev.load import publish
from izev.validate import validate


@pytest.mark.skipif(not os.getenv("DATABASE_URL") or not (CACHE / "manifest.json").exists(),
                    reason="Run python -m izev first with DATABASE_URL configured")
def test_real_snapshot():
    config = settings()
    manifest = json.loads((CACHE / "manifest.json").read_text())
    frames = [profile(CACHE / (item["sha256"] + ".csv"), resource)
              for item, resource in zip(manifest, config.resources, strict=True)]
    batch = validate(frames, config.resources)
    assert not batch.errors
    schema = "test_" + uuid4().hex
    with psycopg.connect(config.database_url, autocommit=True) as db:
        try:
            def install(filename):
                db.execute((ROOT / "sql" / filename).read_text().replace("izev.", schema + "."))

            def snapshot():
                return db.execute(f"""
                    SELECT count(*), sum(hashtextextended(f::text,0)),
                           (SELECT sum(hashtextextended(m::text,0)) FROM {schema}.manifest m)
                    FROM {schema}.fact_request f
                """).fetchone()

            publish(db, batch, manifest, schema=schema)
            first = snapshot()
            assert first[0] == batch.counts["purchases"]
            publish(db, batch, manifest, schema=schema)
            assert snapshot() == first
            broken = [dict(manifest[0], resource_id=str(uuid4())), *manifest[1:]]
            with pytest.raises(psycopg.errors.ForeignKeyViolation):
                publish(db, batch, broken, schema=schema)
            assert snapshot() == first
            install("002_report.sql")
            checks = (ROOT / "sql/003_checks.sql").read_text().replace("izev.", schema + ".")
            assert db.execute(checks).fetchall() == []
            for dates, region in [
                (("2024-05-01", "2024-06-01"), None),
                (("2024-05-01", "2024-06-01"), "Quebec"),
                (("2024-01-01", "2025-01-01"), None),
                (("2024-01-01", "2025-01-01"), "No matches"),
            ]:
                def breakdown(table, date, volume):
                    return db.execute(f"""
                        SELECT province, powertrain, make, model, {volume}
                        FROM {schema}.{table}
                        WHERE {date} >= %s AND {date} < %s
                        AND (%s::text IS NULL OR province=%s)
                        GROUP BY 1,2,3,4 ORDER BY 1,2,3,4
                    """, (*dates, region, region)).fetchall()

                facts = breakdown("fact_request", "request_date", "count(*)")
                view = breakdown("monthly", "month_start", "sum(request_count)")
                assert facts == view
                if region == "No matches":
                    assert not view
                else:
                    total = sum(row[4] for row in view)
                    assert sum(row[4] / total for row in view) == pytest.approx(1)
        finally:
            db.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
