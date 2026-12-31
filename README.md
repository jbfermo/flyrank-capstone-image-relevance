# Image Relevance Engine
Matches images to blog posts by meaning, and answers "no confident match" instead of guessing.
Design: [docs/DESIGN.md](docs/DESIGN.md).

## Architecture
    images -> [worker] vision -> schema check -> metadata -> embed --\
                                                                     cosine rank -> mismatch guard -> review API
    posts  ----------------------[worker] embed --------------------/

Layers: `app/main.py` (HTTP), `app/services` (logic), `app/db` (data), `app/guard` (pure rules),
`app/providers` (Gemini), `app/worker` (background jobs).

## Run
You need Docker Desktop and a free Gemini API key from https://aistudio.google.com.

1. `cp .env.example .env` and set `GEMINI_API_KEY`.
2. `docker compose up --build`
3. In a second terminal: `docker compose exec api python -m scripts.seed`
4. Open http://localhost:8000/docs
5. Click **Authorize** and enter `demo-key` (tenant `default`). `other-key` is a second, empty tenant.
6. `POST /images/batch` with any new `idempotency-key` (e.g. `batch-1`). Wait until
   `GET /jobs/{id}` says done (5+ minutes, because calls are spaced for rate limits).
7. `POST /embeddings/batch` with a new key (e.g. `embed-1`) and wait again (7+ minutes).
8. `GET /posts/{id}/images`, then approve or reject under `/suggestions`.

Tests: `docker compose run --rm api python -m pytest`
Evaluation (after step 6): `docker compose exec api python -m scripts.evaluate`

## Guard
A candidate is refused if its classification confidence is low, its subject differs from the post's,
or its similarity is below the threshold. Every failed rule is reported.

## Evaluation
20 hand-labelled posts, split into tune and test.

- Threshold: 0.69
- Tune top-1 precision: 4/7 = 0.57
- Test top-1 precision: 4/7 = 0.57
- Test correct refusals: 3/3

Every miss returned the correct animal but a different photo from the label.
An earlier run on full-size images scored 0.71 on test; results can vary between
model runs. Any threshold from 0.50 to 0.875 scored the same on the tune posts, so
the subject check, not the threshold, does most of the rejecting. The test set is small.

## Limitations
- The post subject is supplied by the author, not extracted from the text.
- Subjects match through a small synonym table.
- A confident but wrong vision label can pass the guard.
- The eval set is small, and several photos can suit one post although only one is labelled.
- The eval posts were drafted by AI after it had seen the image captions, which may make matching easier.
- Tenants are separated by demo API keys set in `TENANT_API_KEYS`; there is no user management or key rotation.
- Cosine similarity is computed in Python; fine for about 50 images, not for large libraries.
- A single worker is assumed. Failure alerts are log lines only.
- Logged costs are estimates at list price.