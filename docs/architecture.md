# Architecture
`POST /claims` -> `app/extract.py` (read) -> `app/service.py` (one transaction: store, duplicate and
meal-cap SQL, decide with `app/rules.py`, audit) -> response.

- The reader runs before the transaction, so a slow LLM holds no database lock.
- An advisory lock per employee and per bill stops two requests passing the same check.
- The LLM only extracts fields; it never decides. Its cross-check covers total and date.
- Rule limits are in `policy/rules.yaml`. A new kind of rule needs code in `app/rules.py`.
- There is no retrieval (RAG) step: rule numbers come from the code path that fired.

## Where the LLM is used
It never makes a decision.
1. Reading bills that have no fixed labels (cross-checked with the offline reader on total and date).
2. Transcribing a bill photo. The user checks the text before submitting.
3. Explaining a decision (RAG): the deciding clause plus up to two full-text matches from `policy_clauses` are given to the model. A reply that does not name the deciding rule is replaced by a template.

Why full-text search: it stems words and ranks matches ("meal" finds "meals"), which a plain LIKE lookup does not, and nine clauses do not justify a vector store.

## Review queue
`needs_info` claims wait for a reviewer. The call is stored in `reviews`; the automatic decision is not changed. Approval marks the bill approved, so the duplicate index still applies.

## Decision engine
`rules.evaluate` runs every rule and returns pass, fail, hold or skipped for each; the first non-pass decides. The trail, risk flags and the amount within limits are stored in `decisions.details`. Flags and the amount never change a decision. R9 holds a bill that matches an approved one in everything but its number.
