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
1. `cp .env.example .env` and set `GEMINI_API_KEY`.
2. `docker compose up --build`
3. In a second terminal: `docker compose exec api python -m scripts.seed`
4. Open http://localhost:8000/docs
5. `POST /images/batch` with an idempotency key; wait until `GET /jobs/{id}` says done.
6. `POST /embeddings/batch`; wait again.
7. `GET /posts/{id}/images`, then approve or reject under `/suggestions`.

Tests: `docker compose run --rm api python -m pytest`
Evaluation (after step 6): `docker compose exec api python -m scripts.evaluate`

## Guard
A candidate is refused if its classification confidence is low, its subject differs from the post's,
or its similarity is below the threshold. Every failed rule is reported.

## Evaluation
20 hand-labelled posts, split into tune and test.

- Threshold: TODO
- Test top-1 precision: TODO
- Test correct refusals: TODO

## Limitations
- The post subject is supplied by the author, not extracted from the text.
- Subjects match through a small synonym table.
- A confident but wrong vision label can pass the guard.
- The eval set is small, and several photos can suit one post although only one is labelled.
- Tables carry `tenant_id`, but there is no authentication or tenant isolation.
- Cosine similarity is computed in Python; fine for about 50 images, not for large libraries.
- A single worker is assumed. Failure alerts are log lines only.
- Logged costs are estimates at list price.
