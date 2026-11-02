from psycopg import sql

from .config import ROOT


def publish(connection, batch, manifest, *, schema="izev"):
    """Replace the entire snapshot atomically after checking the staged data."""
    counts = batch.counts
    if batch.errors or sum(m["rows"] for m in manifest) != counts["inputs"]:
        raise ValueError(batch.errors or "Manifest row count mismatch")
    with connection.transaction(), connection.cursor() as cur:
        def execute(statement):
            qualified = sql.SQL(statement.replace("izev", "{schema}")).format(
                schema=sql.Identifier(schema)
            )
            cur.execute(qualified)

        execute((ROOT / "sql/001_schema.sql").read_text())
        # Upgrade the previous snapshot inside the same rollback boundary as the load.
        cur.execute("""
            SELECT 1 FROM information_schema.columns
            WHERE table_schema = %s AND table_name = 'fact_request'
              AND column_name = 'transaction_type'
        """, (schema,))
        if cur.fetchone():
            execute("DROP VIEW IF EXISTS izev.monthly")
            execute("ALTER TABLE izev.fact_request DROP COLUMN transaction_type, "
                    "DROP COLUMN eligible_cad")
        execute("CREATE TEMP TABLE files (LIKE izev.manifest INCLUDING ALL) ON COMMIT DROP")
        execute("CREATE TEMP TABLE facts (LIKE izev.fact_request INCLUDING ALL) ON COMMIT DROP")
        with cur.copy("COPY files FROM STDIN") as stream:
            for item in manifest:
                stream.write_row(tuple(item[k] for k in
                                       ("resource_id", "url", "sha256", "retrieved", "rows")))
        with cur.copy("COPY facts FROM STDIN") as stream:
            for row in batch.facts.itertuples(index=False, name=None):
                stream.write_row(row)
        execute("""
            SELECT count(*), count(DISTINCT date_trunc('month',request_date))
            FROM facts
        """)
        if cur.fetchone() != (counts["purchases"], 36):
            raise ValueError("Staged totals differ from profile")
        execute("LOCK TABLE izev.fact_request, izev.manifest IN EXCLUSIVE MODE")
        execute("DELETE FROM izev.fact_request")
        execute("DELETE FROM izev.manifest")
        execute("INSERT INTO izev.manifest SELECT * FROM files")
        execute("INSERT INTO izev.fact_request SELECT * FROM facts")
        execute((ROOT / "sql/002_report.sql").read_text())
