CREATE TABLE IF NOT EXISTS claims (
  claim_id text PRIMARY KEY,
  employee_id text NOT NULL,
  grade text NOT NULL CHECK (grade IN ('G1','G2','G3')),
  trip_purpose text NOT NULL,
  travel_start date NOT NULL,
  travel_end date NOT NULL CHECK (travel_end >= travel_start),
  submitted_on date NOT NULL,
  prior_approval boolean NOT NULL DEFAULT false
);
CREATE TABLE IF NOT EXISTS bills (
  claim_id text PRIMARY KEY REFERENCES claims,
  employee_id text NOT NULL,
  vendor text,
  bill_no text,
  bill_date date,
  category text,
  total numeric(12,2) CHECK (total > 0),
  gstin text,
  raw jsonb NOT NULL,
  approved boolean NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
  claim_id text PRIMARY KEY REFERENCES claims,
  decision text NOT NULL CHECK (decision IN ('approve','reject','needs_info')),
  rule text NOT NULL,
  reason text NOT NULL,
  policy_version text NOT NULL,
  reader text NOT NULL,
  decided_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS claim_history (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  employee_id text NOT NULL,
  expense_date date NOT NULL,
  vendor text NOT NULL,
  bill_no text NOT NULL,
  amount numeric(12,2) NOT NULL CHECK (amount > 0),
  category text NOT NULL
);
-- Policy clauses, searched by the explanation (RAG) step.
CREATE TABLE IF NOT EXISTS policy_clauses (
  rule text PRIMARY KEY,
  body text NOT NULL,
  search tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED
);
-- A finance reviewer's call on a needs_info claim. The automatic decision is left unchanged.
CREATE TABLE IF NOT EXISTS reviews (
  claim_id text PRIMARY KEY REFERENCES claims,
  action text NOT NULL CHECK (action IN ('approve','reject')),
  reviewer text NOT NULL,
  note text NOT NULL,
  reviewed_at timestamptz NOT NULL DEFAULT now()
);
-- Full check trail, risk flags and payable amount for each decision.
ALTER TABLE decisions ADD COLUMN IF NOT EXISTS details jsonb NOT NULL DEFAULT '{}';
