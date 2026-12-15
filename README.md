<div align="center">
 
# Expense Claim Checker
 
**Reads a bill and a claim form, checks them against a numbered policy, and answers *approve*, *reject* or *needs more information*, with the rule and a one-line reason.**
 
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-24%20passing-2ea44f)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-8957e5)
 
ValueHealth AI / ML Intern Hiring Hackathon · Amrita · **Track A**
 
<img src="docs/img/app-light.png" alt="Claim review screen, light theme" width="49%"> <img src="docs/img/app-dark.png" alt="Claim review screen, dark theme" width="49%">
 
</div>
 
> **The idea in one line:** plain, testable code makes every decision. A language model is only allowed to *read* messy bills and *word* explanations, so it can never approve or reject a claim.
 
All data and company details in this repository are synthetic.
 
## Contents
[Why this design](#why-this-design) · [Features](#features) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Policy](#policy) · [API](#api) · [Data](#data) · [Data layer](#data-layer) · [Evaluation](#evaluation) · [Tests](#tests) · [Layout](#repository-layout) · [Limitations](#limitations) · [Team](#who-built-what)
 
## Why this design
Finance reviewers need decisions they can audit. That drove four choices:
 
| Choice | Reason |
|---|---|
| **Rules decide, the LLM does not** | The same claim always gets the same answer, and every answer cites a numbered rule |
| **All rules run, not only the first failure** | The reviewer sees the full trail: pass, fail, hold or skipped |
| **SQL for cross-claim checks** | Duplicates and daily meal totals need the database, with locks so two requests cannot both pass a cap |
| **The system works without an LLM** | Offline reader and template explanations keep it running with no key; the LLM only widens what it can read |
 
## Features
- **Review screen** with claim form, decision panel, review queue, past records and **light and dark themes**
- **Rule trail** for every claim, plus risk flags (near the limit, repeated near-limit meals, weekend bills) and the amount within limits
- **Duplicate detection**, including a changed bill number (R9)
- **Daily meal cap** counted across all of an employee's bills
- **Optional LLM** that reads unfamiliar bill layouts and bill photos, and explains decisions using retrieved policy clauses
- **Reviewer queue** that keeps the automatic decision and the human call side by side
- **Audit record** for every decision: policy version, reader used and the full check trail
 
## Quick start
Needs Docker.
 
```bash
docker compose up --build
```
 
Open <http://localhost:8000> for the app and <http://localhost:8000/docs> for the API.
 
<details>
<summary><b>Optional: turn on the LLM</b></summary>
 
Copy `.env.example` to `.env` and fill in any OpenAI-compatible endpoint. Docker Compose reads it. **Never commit `.env`.**
 
```
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_API_KEY=your-key
LLM_MODEL=gemini-3.1-flash-lite
```
 
Without a key the app still works: it uses the offline reader and template explanations, and photo upload is off.
</details>
 
<details>
<summary><b>Run without Docker</b></summary>
 
Needs Python 3.10+ and PostgreSQL 16 with a database and user named `expense`.
 
```bash
python -m venv .venv && . .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python data/generate.py
export PYTHONPATH=.                             # PowerShell: $env:PYTHONPATH="."
python -m scripts.setup
uvicorn app.api:app
```
 
The app does not read `.env` by itself here; export the variables.
</details>
 
## How it works
```mermaid
flowchart LR
  A[Claim form and bill] --> B[Read the bill<br/>patterns, plus LLM if set]
  B --> C[Look up duplicates<br/>and meals in SQL]
  C --> D[Check every rule]
  D --> E[(Decision, trail, flags)]
  E --> F[Explain: retrieve clauses, LLM words it]
  E --> G[Review queue if held]
```
 
1. **Read.** A pattern-based reader extracts vendor, bill number, date, total and more. With an LLM set, it fills gaps; if the two disagree on total or date, the claim is held.
2. **Look up.** SQL finds duplicates, look-alike bills and the day's approved meals. A per-employee lock stops two requests from both passing the meal cap.
3. **Decide.** All rules run. The first that does not pass decides.
4. **Record.** Claim, bill, decision, policy version, reader and check trail are written in one transaction.
5. **Explain (RAG).** The deciding clause and up to two full-text matches go to the LLM. A reply that does not name the deciding rule is replaced by a template.
 
## Policy
Version 2.1. Full text in [`policy/policy.md`](policy/policy.md), limits in [`policy/rules.yaml`](policy/rules.yaml). Checked in this order:
 
| Rule | Check |
|---|---|
| **R0** | Vendor, bill number, date, category and total are present |
| **R7** | Amounts on the bill agree |
| **R4** | Bill not already approved or paid |
| **R9** | No approved bill from the same employee matching on vendor, date and amount but not number |
| **R5** | Bill date within travel dates |
| **R8** | Submitted within 60 days |
| **R1** | Meals per day: G1 Rs 1,125, G2 Rs 1,250, G3 Rs 1,500 |
| **R2** | Cabs at or after 21:00, or to or from an airport |
| **R3** | Hotel above G1 Rs 2,813, G2 Rs 5,625, G3 Rs 9,375 a night needs prior approval |
| **R6** | Train class: G1 SL/3A/2A; G2 and G3 also 1A |
 
This is a synthetic company policy. Meal, hotel and train limits borrow from Government of India travel allowance rules; see the Basis section of the policy.
 
## API
| Method and path | Purpose |
|---|---|
| `POST /claims` | Submit a claim |
| `GET /claims/{id}` | Stored decision and review |
| `POST /claims/{id}/explain` | Message to the employee with the clauses used |
| `GET /review-queue` | Held claims awaiting review |
| `POST /claims/{id}/review` | Approve or reject a held claim |
| `POST /pdf-text`, `POST /image-text` | Bill text from a PDF or photo |
| `GET /employees/{id}/history` | Past claim records |
| `GET /health`, `GET /version` | Health; commit, model and policy version |
 
Set `COMMIT_SHA` when running in Docker so `/version` can report it:
`COMMIT_SHA=$(git rev-parse HEAD) docker compose up --build`
 
Full reference: [`docs/api.md`](docs/api.md).
 
## Data
Generated by seeded scripts; see [`DATA.md`](DATA.md).
 
| Set | Size | Script |
|---|---|---|
| Dev | 100 claims | `data/generate.py` |
| Test | 46 claims | `data/generate.py` |
| Receipt-style | 61 claims | `data/generate_receipts.py` |
| History | 50,000 rows | `data/generate.py` |
 
## Data layer
PostgreSQL, because the checks need transactions, constraints and sums across claims. A unique partial index blocks approving one bill twice. On the 50,000-row history:
 
| Query | Before index | After index |
|---|---|---|
| Duplicate check | 2.56 ms | **0.03 ms** |
| Employee date range | 2.61 ms | **0.06 ms** |
 
Plans are in [`docs/query_plans.md`](docs/query_plans.md), the model and partitioning design in [`docs/data_model.md`](docs/data_model.md).
 
## Evaluation
Offline reader, no LLM. The baseline is a reader that knows one label per field.
 
| Set | Baseline | System |
|---|---|---|
| Dev (100) | 46% | **100%** |
| Receipt-style (61) | 25% | **100%** |
| Test (46, run once, offline reader) | 33% | **78%** |
 
```bash
docker compose exec app python -m scripts.evaluate dev
```
 
> **Read these scores with care.** One author wrote the generators, reader and rules, so 100% shows they agree, not that real bills will be read correctly. The test set is harder: the offline reader misses 10 of 46 claims, mostly bills in layouts it does not recognise, which it sends to needs-info (R0). On one hand-written bill in a new layout the offline reader returned needs-info; with the LLM added it was approved, which is correct. The LLM paths are not measured on any set. The sets contain no R9 cases; a unit test covers that rule. See [`docs/evaluation.md`](docs/evaluation.md).
 
## Tests
```bash
docker compose exec app pytest
```
24 tests: rules, reader, explanation fallback, review flow, image upload checks and an API smoke test. The LLM is replaced by a stand-in.
 
## Repository layout
```
app/        API, rules, reader, explanation, web page
db/         schema and indexes
policy/     policy text and limits
data/       generators and the small datasets
scripts/    setup, evaluation, query plans
tests/      automated tests
eval/       prediction files
docs/       architecture, data model, API, evaluation, runbook, limitations
```
 
## Limitations
No login, typed or transcribed text only, and held look-alike bills can be genuine. Full list in [`docs/limitations.md`](docs/limitations.md).
 
## AI usage
Built with Claude. Mistakes it made and how they were caught: [`AI_USAGE.md`](AI_USAGE.md).
 
## Who built what
Each member committed their own parts from their own GitHub account.
 
| Member | GitHub | Parts |
|---|---|---|
| Vignesh Ramaswamy | | Database schema and indexes (`db/`), policy and limits (`policy/`), rule engine and claim service (`app/rules.py`, `app/service.py`, `app/db.py`), API and config (`app/api.py`, `app/config.py`), setup and query-plan scripts, tests, `docs/api.md`, `docs/architecture.md`, `docs/data_model.md`, `docs/limitations.md`, `docs/runbook.md`, README |
| Sashaank | | Data generators (`data/`), `DATA.md`, evaluation script and prediction files (`scripts/evaluate.py`, `eval/`), `docs/evaluation.md`, bill reader (`app/extract.py`), LLM client and explanations (`app/llm.py`, `app/explain.py`), web page (`app/static/`), Docker, CI and dependency files |
 
