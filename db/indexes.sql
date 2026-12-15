-- One bill can be approved only once. Repeats are still stored, unapproved, for the audit trail.
CREATE UNIQUE INDEX IF NOT EXISTS bills_no_duplicate
  ON bills (lower(vendor), upper(bill_no), bill_date, total) WHERE approved;
-- Daily meal cap.
CREATE INDEX IF NOT EXISTS bills_meal_day
  ON bills (employee_id, bill_date) INCLUDE (total) WHERE category = 'meal' AND approved;
-- History: duplicate check and employee date-range lookup.
CREATE INDEX IF NOT EXISTS history_duplicate
  ON claim_history (upper(bill_no), lower(vendor), expense_date, amount);
CREATE INDEX IF NOT EXISTS history_employee_date
  ON claim_history (employee_id, expense_date);
