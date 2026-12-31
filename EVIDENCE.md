# Evidence

One pasted proof per requirement in Section 6 of the brief.

## AI processing

### [x] Structured output is schema-validated; invalid responses are never trusted
Test: `test_schema_rejects_bad_output`, `test_invalid_output_is_retried_then_failed`
```
tests/test_classify.py::test_low_confidence_is_flagged_and_rerun_is_safe PASSED
tests/test_classify.py::test_invalid_output_is_retried_then_failed PASSED
tests/test_classify.py::test_budget_stops_calls PASSED
tests/test_guard.py::test_accepts_fox_with_synonym PASSED
tests/test_guard.py::test_rejects_wolf_even_when_similar PASSED
tests/test_guard.py::test_rejects_weak_evidence[args0] PASSED
tests/test_guard.py::test_rejects_weak_evidence[args1] PASSED
tests/test_guard.py::test_rejects_weak_evidence[args2] PASSED
tests/test_guard.py::test_schema_rejects_bad_output PASSED
tests/test_match.py::test_fox_matches_and_wolf_is_refused PASSED
tests/test_match.py::test_no_confident_match PASSED
tests/test_review.py::test_review_rules PASSED
============ 12 passed in 0.44s ============
```

### [x] Low-confidence classifications are flagged
A heavily blurred wolf photo was misread as a dog, and flagged instead of accepted.
```json
{"image_id": 51, "subject": "dog", "category": "animal",
 "caption": "A blurry image showing a dog outdoors.",
 "confidence": 0.45, "flagged": true}
```

### [x] Images are processed by a background batch job with retries
`GET /jobs/2` returned 200 (retries are covered by `test_invalid_output_is_retried_then_failed`):
```json
{
  "id": 2,
  "status": "done",
  "total": 51,
  "done": 51,
  "attempts": 1,
  "error": null
}
```

### [x] Vision and embedding costs are tracked per call
`GET /costs`: 124 calls (53 vision, 71 embedding), estimated total $0.0295 at paid list prices.
Excerpt:
```json
{"id": 1, "job_id": 1, "kind": "vision", "model": "gemini-3.5-flash-lite",
 "tokens": 1289, "cost_usd": 0.0006067, "created_at": "2026-12-24T08:15:14"}
{"id": 11, "job_id": 1, "kind": "vision", "model": "gemini-3.5-flash-lite",
 "tokens": 0, "cost_usd": 0, "created_at": "2026-12-24T08:17:30"}
{"id": 54, "job_id": 3, "kind": "embedding", "model": "gemini-embedding-001",
 "tokens": 24, "cost_usd": 0.0000036, "created_at": "2026-12-24T09:22:24"}
```
Embedding token counts are estimated from text length.

## Matching system
### [x] Embeddings stored; posts return ranked suggestions
`GET /posts/1/images` (top 3):
```
match
0.9254  red fox  red_fox/pexels-brettjordan-8650973.jpg
0.9122  red fox  red_fox/pexels-heinrich-89263.jpg
0.8827  red fox  red_fox/pexels-sunny67-36699093.jpg
```

### [x] "red fox" matches "Vulpes vulpes"
`GET /posts/3/images`, a post that never uses the word "fox" (top 3 and best wolf):
```
match
0.9079  red fox  accepted
0.8666  red fox  accepted
0.8604  red fox  accepted
0.8523  wolf     rejected: expected red fox, detected wolf
```
The guard maps "Vulpes vulpes" to "red fox" with a synonym table; ranking uses embeddings.

## Safety layer
### [x] Guard rejects the wolf on a fox post
`POST /posts/1/check` with `{"image_id": 43}`:
```json
{"image_id": 43, "subject": "wolf", "score": 0.8303, "accepted": false,
 "reasons": ["Subject mismatch: expected red fox, detected wolf"]}
```

### [x] Rejections include a human-readable explanation
See the `reasons` field above.

### [x] "No confident match" with reasons
`GET /posts/15/images` (penguin post, excerpt):
```json
{"result": "no confident match", "suggestions": [],
 "rejected": [{"subject": "bear", "score": 0.7603,
   "reasons": ["Subject mismatch: expected penguin, detected bear"]}]}
```

## Backend


### [x] Database models and required indexes
Models in `app/db/models.py`, created by Alembic migration. `psql -c "\di"` shows 42 indexes, including:
```
images_tenant_id_sha256_key               images            (no duplicate images)
ix_image_metadata_subject                 image_metadata
embeddings_owner_type_owner_id_model_key  embeddings        (one per item and model)
suggestions_post_id_image_id_key          suggestions
reviews_suggestion_id_key                 reviews           (one review per suggestion)
uq_jobs_tenant_key                        jobs              (a retried request queues once per tenant)
ix_jobs_status                            jobs
ix_ai_calls_job_id                        ai_calls
```

### [x] Validated endpoints and review workflow (approve / reject / inspect why)
```
POST /suggestions/1/approve -> 200 {"image": "red_fox/pexels-brettjordan-8650973.jpg",
  "guard_accepted": true, "review": {"decision": "approved", "note": "looks right"}}
POST /suggestions/4/approve -> 409 {"detail": "The guard refused this pairing, so it cannot be approved"}
GET  /suggestions/4         -> 200 {"image": "wolf/pexels-davidohboy-7516971.jpg",
  "guard_accepted": false, "reasons": ["Subject mismatch: expected red fox, detected wolf"]}
```

### [x] Isolated tenants
`test_tenants_cannot_see_each_others_data` passed (13 passed in total).
With `other-key`, `GET /posts` returns `[]`.

## Quality and documentation
### [x] Labeled eval set; top-1 precision in README
`python -m scripts.evaluate`:
    Best tune thresholds: 0.5 to 0.88; chosen 0.69
    [tune] top-1 precision: 6/7 = 0.86, correct refusals: 3/3
    [test] top-1 precision: 5/7 = 0.71, correct refusals: 3/3

### [x] README with architecture diagram and required files
See README.md (Architecture), capstone.yaml, EVIDENCE.md, BUILDLOG.md, .env.example, LICENSE.