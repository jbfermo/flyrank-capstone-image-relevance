import pytest

from app.services.review import Conflict, decide
from app.db.models import Suggestion
from tests.test_match import library
from app.services.match import suggest


def test_review_rules():
    db, post = library(["wolf", "red fox"], "red fox")
    result = suggest(db, post)
    good = db.get(Suggestion, result["suggestions"][0]["suggestion_id"])
    bad = db.get(Suggestion, result["rejected"][0]["suggestion_id"])
    assert decide(db, good, "approved", None) == decide(db, good, "approved", None)
    with pytest.raises(Conflict):
        decide(db, good, "rejected", None)
    with pytest.raises(Conflict):
        decide(db, bad, "approved", None)
