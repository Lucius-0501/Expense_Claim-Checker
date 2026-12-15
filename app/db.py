import psycopg
from psycopg.rows import dict_row

from . import config

MEAL_SQL = """
SELECT COALESCE(SUM(total), 0) AS spent FROM bills
WHERE employee_id = %s AND bill_date = %s AND category = 'meal' AND approved
"""
HISTORY_DUP_SQL = """
SELECT 1 FROM claim_history
WHERE upper(bill_no) = upper(%s) AND lower(vendor) = lower(%s)
  AND expense_date = %s AND amount = %s LIMIT 1
"""
BILL_DUP_SQL = """
SELECT 1 FROM bills
WHERE lower(vendor) = lower(%s) AND upper(bill_no) = upper(%s) AND bill_date = %s
  AND total = %s AND approved LIMIT 1
"""
NEAR_DUP_SQL = """
SELECT bill_no FROM bills
WHERE employee_id = %s AND bill_date = %s AND approved AND lower(vendor) = lower(%s)
  AND total = %s AND upper(bill_no) <> upper(%s) LIMIT 1
"""
NEAR_LIMIT_SQL = """
SELECT count(*) AS n FROM bills
WHERE employee_id = %s AND category = 'meal' AND approved
  AND bill_date >= %s::date - 30 AND bill_date < %s::date AND total BETWEEN %s AND %s
"""
EMPLOYEE_SQL = """
SELECT expense_date, vendor, bill_no, amount, category FROM claim_history
WHERE employee_id = %s AND expense_date BETWEEN %s AND %s ORDER BY expense_date LIMIT 500
"""


def connect(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or config.DATABASE_URL, row_factory=dict_row, connect_timeout=5)


def apply_sql(conn: psycopg.Connection, name: str) -> None:
    conn.execute((config.ROOT / "db" / name).read_text())
    conn.commit()
