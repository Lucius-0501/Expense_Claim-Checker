# API (OpenAPI at /docs)
| Endpoint | Purpose |
|---|---|
| POST /claims | decide a claim; repeating a claim_id returns the stored decision |
| GET /claims/{claim_id} | stored decision |
| GET /employees/{id}/history?start=&end= | past claims |
| POST /pdf-text | text from a PDF bill (no scans) |
| GET /health, GET /version | status; commit, model, policy version |

The API has no authentication. Do not deploy it publicly with real data.

- `POST /image-text` (PNG/JPEG, 4 MB; needs an LLM)
- `POST /claims/{id}/explain`
- `GET /review-queue`
- `POST /claims/{id}/review` with `action`, `reviewer`, `note`
