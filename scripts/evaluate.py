"""Tune the threshold on the 'tune' posts, then measure once on the 'test' posts."""
import json
from pathlib import Path

from sqlalchemy import select

from app.config import settings
from app.db.models import Post
from app.db.session import SessionLocal
from app.services.match import judge


def first_pick(results, threshold):
    """Top suggestion at this threshold, keeping the other guard rules."""
    settings.similarity_threshold = threshold
    for r in results:
        if r["score"] >= threshold and not [x for x in r["reasons"] if not x.startswith("Similarity")]:
            return r
    return None


def score(cases, threshold):
    match_ok = match_n = none_ok = none_n = 0
    for case in cases:
        pick = first_pick(case["results"], threshold)
        if case["correct"] is None:
            none_n += 1
            none_ok += pick is None
        else:
            match_n += 1
            match_ok += bool(pick) and pick["path"] == case["correct"]
    return match_ok, match_n, none_ok, none_n


def load():
    posts = {p["id"]: p["title"] for p in json.loads(Path("data/posts.json").read_text(encoding="utf-8"))}
    labels = json.loads(Path("data/eval_set.json").read_text(encoding="utf-8"))
    settings.similarity_threshold = 0.0  # collect verdicts without the threshold rule
    cases = []
    with SessionLocal() as db:
        db.info["tenant"] = "default"
        for label in labels:
            post = db.scalar(select(Post).where(Post.title == posts[label["post_id"]]).limit(1))
            if not post:
                raise SystemExit(f"Post not seeded: {label['post_id']}")
            cases.append({"id": label["post_id"], "split": label["split"],
                          "correct": label["correct_image"], "results": judge(db, post)})
    return cases


def main():
    cases = load()
    tune = [c for c in cases if c["split"] == "tune"]
    test = [c for c in cases if c["split"] == "test"]
    grid = [round(0.50 + i * 0.005, 3) for i in range(91)]
    totals = {t: score(tune, t)[0] + score(tune, t)[2] for t in grid}
    best = [t for t in grid if totals[t] == max(totals.values())]
    threshold = best[len(best) // 2]
    print(f"Best tune thresholds: {best[0]} to {best[-1]}; chosen {threshold}")
    for name, group in (("tune", tune), ("test", test)):
        match_ok, match_n, none_ok, none_n = score(group, threshold)
        print(f"\n[{name}] top-1 precision: {match_ok}/{match_n} = {match_ok / max(match_n, 1):.2f}")
        print(f"[{name}] correct refusals: {none_ok}/{none_n}")
        for case in group:
            pick = first_pick(case["results"], threshold)
            got = pick["path"] if pick else None
            print(f"  {'OK  ' if got == case['correct'] else 'MISS'} {case['id']}: got {got}")


if __name__ == "__main__":
    main()
