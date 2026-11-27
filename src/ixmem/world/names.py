"""Syllable-based fictional names: unique, 2-3 tokens with the memory tokenizer, not real common names."""

from __future__ import annotations

import random
from collections.abc import Callable

ONSETS = [
    "b", "d", "f", "g", "k", "l", "m", "n", "p", "r", "s", "t", "v", "z", "br", "dr", "kr", "tr",
    "st", "sh", "th", "ch", "gr", "pl", "vr", "q", "j", "y", "h", "w",
]  # fmt: skip
VOWELS = ["a", "e", "i", "o", "u", "ai", "ei", "ou", "ae", "y"]
CODAS = ["", "", "", "n", "r", "l", "s", "th", "m", "k", "x", "nd", "rn"]

# Small blocklist of real common names / places (lowercase). A candidate whose any part matches is rejected.
BLOCKLIST = frozenset(
    """
    james john robert michael william david richard joseph thomas charles mary patricia jennifer linda
    elizabeth barbara susan jessica sarah karen anna maria emma olivia noah liam mia ava sophia lucas
    leo max sam ben dan tom tim kim lee ali omar raj ravi rao riya kabir arjun priya amit anil sunil
    rahul neha pooja maya nina lena sara mila luna zara aria ella eva ivy ada ana ian eli smith johnson
    williams brown jones garcia miller davis rodriguez martinez wilson anderson taylor thomas moore
    martin jackson white harris clark lewis young walker hall allen king wright scott green baker adams
    nelson hill campbell mitchell roberts carter phillips evans turner torres parker mehta sen das patel
    shah singh kumar gupta khan sharma iyer nair rao reddy pune delhi mumbai paris london rome berlin
    tokyo dublin oslo lima cairo dubai doha kyiv riga madrid vienna prague milan naples lyon nice porto
    boston denver dallas austin miami seattle india china japan france spain italy chile peru cuba iran
    iraq mali chad togo fiji oman harvard yale oxford stanford berkeley cornell piano violin cello flute
    guitar drums harp oboe viola tuba sitar banjo and the of in at on for with born works plays mentor
    who what where
    """.split()
)


def _syllable(r: random.Random) -> str:
    return r.choice(ONSETS) + r.choice(VOWELS) + r.choice(CODAS)


def make_word(r: random.Random, syllables_min: int, syllables_max: int) -> str:
    n = r.randint(syllables_min, syllables_max)
    return "".join(_syllable(r) for _ in range(n)).capitalize()


def is_blocked(name: str) -> bool:
    return any(part.lower() in BLOCKLIST for part in name.split())


def generate_names(
    r: random.Random,
    n: int,
    count_tokens: Callable[[str], int],
    min_tokens: int,
    max_tokens: int,
    syllables_min: int,
    syllables_max: int,
    taken: set[str],
    two_part: bool,
    max_attempts: int,
) -> list[str]:
    """Draw `n` unique names. `taken` holds lowercase names already used (updated in place).

    Token count is measured on " " + name (names appear mid-sentence).
    """
    out: list[str] = []
    attempts = 0
    while len(out) < n:
        attempts += 1
        if attempts > max_attempts:
            raise RuntimeError(f"could not draw {n} names in {max_attempts} attempts (got {len(out)})")
        if two_part:
            name = (
                f"{make_word(r, syllables_min, syllables_max)} {make_word(r, syllables_min, syllables_max)}"
            )
        else:
            name = make_word(r, syllables_min, syllables_max)
        key = name.lower()
        if key in taken or is_blocked(name) or len(name) < 3:
            continue
        if not (min_tokens <= count_tokens(" " + name) <= max_tokens):
            continue
        taken.add(key)
        out.append(name)
    return out
