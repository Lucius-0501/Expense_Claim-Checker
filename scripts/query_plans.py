"""EXPLAIN ANALYZE for the history queries, before and after indexes."""
from app import config, db

QUERIES = {
    "Duplicate check": (db.HISTORY_DUP_SQL, ("H0025000", "Green Bowl", "2025-06-01", 500)),
    "Employee date range": (db.EMPLOYEE_SQL, ("H-042", "2025-03-01", "2025-04-30")),
}
INDEXES = ["history_duplicate", "history_employee_date"]


def plan(conn, sql, params):
    cursor = conn.execute("EXPLAIN (ANALYZE, BUFFERS) " + sql, params)
    return "\n".join(r["QUERY PLAN"] for r in cursor.fetchall())


report = ["# Query plans on the 50,000-row history", ""]
with db.connect() as conn:
    for index in INDEXES:
        conn.execute(f"DROP INDEX IF EXISTS {index}")
    conn.execute("ANALYZE claim_history")
    before = {n: plan(conn, *q) for n, q in QUERIES.items()}
    db.apply_sql(conn, "indexes.sql")
    conn.execute("ANALYZE claim_history")
    after = {n: plan(conn, *q) for n, q in QUERIES.items()}
for name in QUERIES:
    for when, plans in (("Before", before), ("After", after)):
        report += [f"## {name}: {when.lower()} index", "```", plans[name], "```", ""]
(config.ROOT / "docs" / "query_plans.md").write_text("\n".join(report))
print("\n".join(report))
