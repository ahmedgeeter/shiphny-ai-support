import pytest

from app.services.fallback_responses import detect_intent
from scripts.eval_intents import evaluate


@pytest.mark.parametrize("message", ["عندي مشكلة", "عندي مشكله", "عندي مُشكلة"])
def test_arabic_spelling_variants_share_an_intent(message):
    assert detect_intent(message) == "complaint"


def test_intent_detection_does_not_regress():
    """The floors are the scores measured when the question set was added."""
    scores = evaluate()
    assert scores["tuning"]["correct"] >= 43
    assert scores["held_out"]["correct"] >= 14
