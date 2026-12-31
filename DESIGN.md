# Design: AI Image Understanding & Content Matching Engine

## Problem
Given ~50 images and a set of blog posts, suggest the right image for each post, or answer
"no confident match" with reasons. A wrong match is worse than no match.

## Non-goal
No frontend. Review happens through API endpoints.

## Layers
api (HTTP) -> services (logic) -> db (data). `guard` is pure logic with no I/O.
`providers` wraps model calls. `worker` runs slow jobs outside requests.

## Flow
    images -> [job] vision -> schema check -> image_metadata -> [job] embed(subject + caption) --\
                                                                                                 cosine rank -> guard -> suggestion -> review
    posts  -> [job] embed(title + body) ---------------------------------------------------------/
The post's subject is supplied by its author and checked by the guard.

## Image metadata
subject, category, attributes[], caption, confidence (0-1). Extra fields are rejected.
Invalid output is retried. After 3 failures the image is skipped and the job is marked failed.
Confidence below MIN_CONFIDENCE flags the image.

## Guard rules (in order)
1. Image is not flagged (confidence >= MIN_CONFIDENCE).
2. Post subject and image subject match after synonym normalisation.
3. Cosine similarity >= SIMILARITY_THRESHOLD (0.69).
All failed rules are reported. The threshold is chosen using only the tuning split.

## Tenancy
Every table carries tenant_id. All endpoints except /health require an X-API-Key header,
which maps to one tenant. Queries are filtered by that tenant.

## Data model
| Table | Key fields | Constraint / index |
|---|---|---|
| images | path, sha256 | unique (tenant_id, sha256) |
| image_metadata | image_id, subject, category, caption, confidence, flagged | unique image_id; subject |
| tags | name | unique (tenant_id, name) |
| image_tags | image_id, tag_id | unique (image_id, tag_id) |
| embeddings | owner_type, owner_id, model, vector | unique (owner_type, owner_id, model) |
| posts | title, body, subject | |
| suggestions | post_id, image_id, score, accepted, reasons | unique (post_id, image_id) |
| reviews | suggestion_id, decision, note | unique suggestion_id |
| jobs | type, status, attempts, total, done, error, idempotency_key | unique (tenant_id, idempotency_key); status |
| ai_calls | job_id, kind, model, tokens, cost_usd | job_id; created_at |

## API
| Method | Path | Purpose |
|---|---|---|
| GET | /health | liveness check |
| POST | /images/batch | queue classification (idempotency key) |
| POST | /embeddings/batch | queue embeddings (idempotency key) |
| GET | /jobs/{id} | progress |
| GET | /images/metadata | classification results |
| GET, POST | /posts | list or create posts |
| GET | /posts/{id}/images | ranked suggestions or "no confident match" |
| POST | /posts/{id}/check | run one image through the guard |
| GET | /suggestions, /suggestions/{id} | why each was selected or refused |
| POST | /suggestions/{id}/approve, /reject | review |
| GET | /costs | per-call cost log |

## Reliability
Model calls are tried at most 3 times, with an increasing delay. A failed job is logged as an alert.
A daily call budget (DAILY_CALL_BUDGET) limits use of the free tier.