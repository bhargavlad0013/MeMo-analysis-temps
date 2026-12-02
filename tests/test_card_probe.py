"""All-kinds card probe and hash stability of run ids when new config fields sit at their defaults."""

from __future__ import annotations

from ixmem.config import load_exp_config
from ixmem.memory.card_probe import name_set, sample_card_probe, score_card_probe
from ixmem.utils.io import write_jsonl
from ixmem.utils.runs import make_run_id


def test_killtest_run_ids_unchanged():
    """Adding hash-neutral fields must not orphan the v1 kill-test runs (results/runs/*_9550ba3d)."""
    r = load_exp_config("configs/exp/killtest.yaml")
    assert make_run_id(r, "F+B", 0) == "killtest_F+B_smollm135m_s0_9550ba3d"
    r2 = load_exp_config("configs/exp/killtest2.yaml")
    assert not make_run_id(r2, "F+B", 0).endswith("9550ba3d")


def test_name_set_order_free():
    assert name_set(" Riya Sen, Kabir Das") == name_set("Kabir Das and Riya Sen.")
    assert name_set("Pune") != name_set("Pune, Delhi")


class _EchoMemory:
    def __init__(self, table):
        self.table = table

    def ask_batch(self, texts, max_new_tokens):
        return [self.table.get(t, " nobody") for t in texts]


def test_sample_and_score(tmp_path):
    cards = [
        {"id": "a", "kind": "forward", "form": "qa", "prompt": "Q: f1 A:", "answer": "X"},
        {"id": "b", "kind": "forward", "form": "statement", "prompt": "", "answer": "X", "text": "s"},
        {"id": "c", "kind": "backward", "form": "qa", "prompt": "Q: b1 A:", "answer": "P, Q"},
        {
            "id": "d",
            "kind": "join",
            "join_kind": "intersect",
            "form": "qa",
            "prompt": "Q: j1 A:",
            "answer": "Q",
        },
    ]
    p = tmp_path / "cards.jsonl"
    write_jsonl(p, cards)
    items = sample_card_probe(p, 10, 0)
    assert set(items) == {"forward", "backward", "join"} and len(items["forward"]) == 1
    assert items["backward"][0]["is_set"] and items["join"][0]["is_set"]
    acc = score_card_probe(_EchoMemory({"Q: f1 A:": " X", "Q: b1 A:": " Q, P"}), items, 16, 96)
    assert acc == {"forward": 1.0, "backward": 1.0, "join": 0.0}
