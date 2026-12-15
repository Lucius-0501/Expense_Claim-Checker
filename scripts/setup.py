"""Create schema, load the 50,000-row history, create indexes. Safe to run again."""
from app import config, db, explain

with db.connect() as conn:
    db.apply_sql(conn, "schema.sql")
    if not conn.execute("SELECT 1 FROM claim_history LIMIT 1").fetchone():
        path = config.ROOT / "data" / "history.csv"
        columns = "employee_id, expense_date, vendor, bill_no, amount, category"
        with conn.cursor().copy(f"COPY claim_history ({columns}) FROM STDIN (FORMAT csv)") as copy:
            copy.write(path.read_text())
    db.apply_sql(conn, "indexes.sql")
    explain.load_clauses(conn)
    conn.execute("ANALYZE")
print("database ready")
