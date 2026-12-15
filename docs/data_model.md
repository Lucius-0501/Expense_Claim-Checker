# Data model
PostgreSQL: the checks need transactions, constraints and sums across claims.

| Table | Purpose |
|---|---|
| claims | claim form |
| bills | extracted fields, raw text and fields as JSONB, whether approved |
| decisions | audit record (one per claim) |
| claim_history | 50,000 synthetic paid claims |

| Index | Query |
|---|---|
| bills_no_duplicate (unique, approved only) | duplicate check; blocks double approval |
| bills_meal_day (partial, covering) | daily meal total |
| history_duplicate | duplicate check against history |
| history_employee_date | employee date-range lookup |

`decisions.details` (JSONB) holds the full check trail, risk flags and amount within limits.

Plans for the two history queries are in `query_plans.md`. The `bills` table is too small in this
build for its plans to mean anything.

Partitioning (not implemented): at 50 million rows, range-partition history by month of
expense_date. Date-range queries would prune partitions; a duplicate check includes the date, so it
prunes too. Queries without a date would touch every partition.

- `policy_clauses(rule, body, search tsvector)`, no index for nine rows, loaded from `policy/policy.md`.
- `reviews(claim_id, action, reviewer, note, reviewed_at)`, one review per claim.
