"""Failure attribution labels and the error-model product, on hand-built traces."""

from __future__ import annotations

import pytest

from ixmem.eval.attribution import label_failure
from ixmem.eval.error_model import error_model_table, predict_question
from ixmem.questions.plans import Bwd, Fwd, Intersect, Minus, lit, ref

SHARED_Q = {
    "type": "shared",
    "plan": [Fwd(lit("p1"), "works_at"), Bwd("works_at", ref(0)), Minus(1, lit("p1"))],
}
INTER_Q = {"type": "intersect", "plan": [Bwd("born_in", lit("c1")), Bwd("plays", lit("i1")), Intersect(0, 1)]}
GOLD_SHARED = [["k1"], ["p1", "p2", "p3"], ["p2", "p3"]]
GOLD_INTER = [["p1", "p2"], ["p2", "p4"], ["p2"]]


def _trace(outputs, over=False):
    return {"step_outputs": outputs, "over_budget": over}


@pytest.mark.parametrize(
    "q,gold,outputs,label",
    [
        (SHARED_Q, GOLD_SHARED, [["k2"], ["p1", "p9"], ["p9"]], "fwd_wrong"),
        (SHARED_Q, GOLD_SHARED, [["k1"], ["p1", "p2"], ["p2"]], "bwd_missing"),
        (SHARED_Q, GOLD_SHARED, [["k1"], ["p1", "p2", "p3", "p7"], ["p2", "p3", "p7"]], "bwd_extra"),
        (INTER_Q, GOLD_INTER, [["p1", "p2"], ["p2"], ["p2"]], "bwd_missing"),
        (INTER_Q, GOLD_INTER, [["p1", "p2"], ["p2", "p4"], []], "set_op"),
    ],
)
def test_labels(q, gold, outputs, label):
    assert label_failure(q, _trace(outputs), gold) == label


def test_over_budget_label():
    assert label_failure(SHARED_Q, _trace([], over=True), GOLD_SHARED) == "over_budget"


PROBES = {
    "forward": {"overall": 0.5, "by_relation": {"works_at": {"acc": 0.9, "n": 10}}},
    "backward": {
        "overall": {"exact": 0.3},
        "by_bin": {"2-3": {"exact": 0.6}, "1": {"exact": 0.95}},
        "by_relation_bin": {"works_at": {"2-3": {"exact": 0.8}}, "born_in": {"2-3": {"exact": 0.7}}},
    },
}
BINS = [1, 2, 4, 8, 16]


def test_product_of_step_probabilities():
    # shared: fwd works_at (0.9) x bwd works_at list of 3 -> bin 2-3 (0.8)
    assert predict_question(SHARED_Q, GOLD_SHARED, PROBES, BINS) == pytest.approx(0.9 * 0.8)
    # intersect: born_in 2-3 (0.7) x plays 2-3 (no cell -> pooled bin 0.6)
    assert predict_question(INTER_Q, GOLD_INTER, PROBES, BINS) == pytest.approx(0.7 * 0.6)


def test_table():
    t = error_model_table([SHARED_Q, SHARED_Q], [GOLD_SHARED, GOLD_SHARED], [True, False], PROBES, BINS)
    row = t["by_type"]["shared"]
    assert row["observed"] == 0.5 and row["predicted"] == pytest.approx(0.72)
    assert t["mean_abs_error"] == pytest.approx(0.22)
