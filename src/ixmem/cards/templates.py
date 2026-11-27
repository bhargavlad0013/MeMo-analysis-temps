"""Two disjoint template sets per relation: A (training cards) and B (queries and tests).

QA templates hold only the question; cards render them as "Q: <question> A: <answer>".
Placeholders: {s} subject, {o} object/value, {l} list of names, {c1}/{c2} conditions, {a}/{b} compare pair.
"""

from __future__ import annotations

import re

Family = dict[str, dict[str, list[str]]]  # relation -> {"A_stmt","A_qa","B_stmt","B_qa"} -> templates

FORWARD: Family = {
    "born_in": {
        "A_stmt": ["{s} was born in {o}.", "{s}'s birthplace is {o}.", "The city where {s} was born is {o}.",
                   "{s} came into the world in {o}."],
        "A_qa": ["Where was {s} born?", "What is {s}'s birthplace?", "In which city was {s} born?",
                 "What city was {s} born in?"],
        "B_stmt": ["{o} is the city of birth of {s}.", "The birth city of {s} is {o}."],
        "B_qa": ["Which city is the birthplace of {s}?", "Name the city {s} was born in."],
    },
    "works_at": {
        "A_stmt": ["{s} works at {o}.", "{s} is employed by {o}.", "{s}'s employer is {o}.",
                   "The company {s} works for is {o}."],
        "A_qa": ["Where does {s} work?", "Who employs {s}?", "Which company does {s} work for?",
                 "What is {s}'s employer?"],
        "B_stmt": ["{o} is the employer of {s}.", "The workplace of {s} is {o}."],
        "B_qa": ["At which company is {s} employed?", "Name the company that {s} works at."],
    },
    "studied_at": {
        "A_stmt": ["{s} studied at {o}.", "{s} is an alumnus of {o}.", "{s} went to university at {o}.",
                   "The university {s} attended is {o}."],
        "A_qa": ["Where did {s} study?", "Which university did {s} attend?", "What university did {s} go to?",
                 "Where did {s} go to university?"],
        "B_stmt": ["{o} is the alma mater of {s}.", "The university of {s} was {o}."],
        "B_qa": ["What is the alma mater of {s}?", "Name the university where {s} studied."],
    },
    "plays": {
        "A_stmt": ["{s} plays the {o}.", "{s} is a {o} player.", "The instrument {s} plays is the {o}.",
                   "{s} performs on the {o}."],
        "A_qa": ["What instrument does {s} play?", "Which instrument does {s} play?", "What does {s} play?",
                 "What is {s}'s instrument?"],
        "B_stmt": ["The {o} is the instrument of {s}.", "{s} is a musician who plays the {o}."],
        "B_qa": ["Which musical instrument is played by {s}?", "Name the instrument that {s} plays."],
    },
    "mentor": {
        "A_stmt": ["{s}'s mentor is {o}.", "{s} was mentored by {o}.", "The mentor of {s} is {o}.",
                   "{o} mentored {s}."],
        "A_qa": ["Who is {s}'s mentor?", "Who mentored {s}?", "Who is the mentor of {s}?",
                 "Who was {s} mentored by?"],
        "B_stmt": ["{o} served as mentor to {s}.", "The person who guided {s} as a mentor is {o}."],
        "B_qa": ["Which person acted as the mentor of {s}?", "Name the mentor that {s} had."],
    },
    "birth_year": {
        "A_stmt": ["{s} was born in the year {o}.", "{s}'s birth year is {o}.", "{s} has a birth year of {o}.",
                   "The year of {s}'s birth is {o}."],
        "A_qa": ["In what year was {s} born?", "What is {s}'s birth year?", "When was {s} born?",
                 "Which year was {s} born in?"],
        "B_stmt": ["{o} is the year when {s} was born.", "The birth of {s} took place in {o}."],
        "B_qa": ["Tell me the year of birth of {s}.", "Name the year in which {s} was born."],
    },
    "headquartered_in": {
        "A_stmt": ["{s} is headquartered in {o}.", "{s} has its headquarters in {o}.",
                   "The headquarters of {s} are in {o}.", "{s} is based in {o}."],
        "A_qa": ["Where is {s} headquartered?", "Where are {s}'s headquarters?", "In which city is {s} based?",
                 "What city is {s} headquartered in?"],
        "B_stmt": ["{o} hosts the head office of {s}.", "The head office of {s} is located in {o}."],
        "B_qa": ["Which city hosts the head office of {s}?", "Name the city where {s} has its head office."],
    },
    "founded_year": {
        "A_stmt": ["{s} was founded in {o}.", "{s} was established in {o}.", "The founding year of {s} is {o}.",
                   "{s} dates from {o}."],
        "A_qa": ["When was {s} founded?", "In what year was {s} founded?", "What is {s}'s founding year?",
                 "When was {s} established?"],
        "B_stmt": ["{o} is the year {s} was set up.", "The creation of {s} happened in {o}."],
        "B_qa": ["In which year was {s} set up?", "Name the year when {s} was created."],
    },
    "in_country": {
        "A_stmt": ["{s} is in {o}.", "{s} is a city in {o}.", "{s} is located in {o}.", "The country of {s} is {o}."],
        "A_qa": ["Which country is {s} in?", "In what country is {s}?", "Where is {s} located?",
                 "What country is {s} part of?"],
        "B_stmt": ["{o} is the country that contains {s}.", "The nation where {s} lies is {o}."],
        "B_qa": ["Which nation contains the city {s}?", "Name the country where {s} lies."],
    },
}  # fmt: skip

BACKWARD: Family = {
    "born_in": {
        "A_stmt": ["Born in {o}: {l}.", "People born in {o}: {l}.", "{o} is the birthplace of {l}.",
                   "The people born in {o} are {l}."],
        "A_qa": ["Who was born in {o}?", "Which people were born in {o}?", "Name everyone born in {o}.",
                 "List the people whose birthplace is {o}."],
        "B_stmt": ["Everyone whose city of birth is {o}: {l}.", "The natives of {o} are {l}."],
        "B_qa": ["Who are all the people with {o} as their birth city?",
                 "Give every person whose city of birth is {o}."],
    },
    "works_at": {
        "A_stmt": ["Works at {o}: {l}.", "Employees of {o}: {l}.", "{o} employs {l}.",
                   "The people who work at {o} are {l}."],
        "A_qa": ["Who works at {o}?", "Who are the employees of {o}?", "Name everyone who works at {o}.",
                 "List the people employed by {o}."],
        "B_stmt": ["The staff of {o}: {l}.", "Everyone on the payroll of {o}: {l}."],
        "B_qa": ["Who are all the people on the staff of {o}?", "Give every person whose employer is {o}."],
    },
    "studied_at": {
        "A_stmt": ["Studied at {o}: {l}.", "Alumni of {o}: {l}.", "{o} educated {l}.",
                   "The people who studied at {o} are {l}."],
        "A_qa": ["Who studied at {o}?", "Who are the alumni of {o}?", "Name everyone who studied at {o}.",
                 "List the people who attended {o}."],
        "B_stmt": ["Graduates of {o}: {l}.", "Everyone whose alma mater is {o}: {l}."],
        "B_qa": ["Who are all the graduates of {o}?", "Give every person whose alma mater is {o}."],
    },
    "plays": {
        "A_stmt": ["Plays the {o}: {l}.", "{o} players: {l}.", "The {o} is played by {l}.",
                   "The people who play the {o} are {l}."],
        "A_qa": ["Who plays the {o}?", "Who are the {o} players?", "Name everyone who plays the {o}.",
                 "List the people who play the {o}."],
        "B_stmt": ["Musicians on the {o}: {l}.", "Everyone whose instrument is the {o}: {l}."],
        "B_qa": ["Who are all the musicians that perform on the {o}?",
                 "Give every person whose instrument is the {o}."],
    },
    "headquartered_in": {
        "A_stmt": ["Headquartered in {o}: {l}.", "Companies based in {o}: {l}.", "{o} is home to {l}.",
                   "The companies headquartered in {o} are {l}."],
        "A_qa": ["Which companies are headquartered in {o}?", "Which companies are based in {o}?",
                 "Name every company headquartered in {o}.", "List the companies based in {o}."],
        "B_stmt": ["Firms with a head office in {o}: {l}.", "Every company whose head office is in {o}: {l}."],
        "B_qa": ["Which firms have their head office in {o}?", "Give every company whose head office is in {o}."],
    },
}  # fmt: skip

# Noun phrases for "the object of relation r applied to {s}", used to build chain compositions.
ROLE_PHRASES: dict[str, dict[str, list[str]]] = {
    "mentor": {"A": ["{s}'s mentor", "the mentor of {s}"],
               "B": ["the person who mentored {s}", "the one who served as mentor to {s}"]},
    "born_in": {"A": ["{s}'s birthplace", "the city where {s} was born"],
                "B": ["the birth city of {s}", "the city {s} came from"]},
    "works_at": {"A": ["{s}'s employer", "the company {s} works for"],
                 "B": ["the firm employing {s}", "the company that employs {s}"]},
    "headquartered_in": {"A": ["the headquarters city of {s}", "the city where {s} is headquartered"],
                         "B": ["the head-office city of {s}", "the city hosting the head office of {s}"]},
}  # fmt: skip

# Verb phrases "who {c}" for intersection conditions.
CONDITIONS: dict[str, dict[str, list[str]]] = {
    "born_in": {"A": ["was born in {o}"], "B": ["has {o} as birth city"]},
    "works_at": {"A": ["works at {o}"], "B": ["is on the staff of {o}"]},
    "studied_at": {"A": ["studied at {o}"], "B": ["graduated from {o}"]},
    "plays": {"A": ["plays the {o}"], "B": ["performs on the {o}"]},
}

INTERSECT: dict[str, list[str]] = {
    "A_stmt": ["Everyone who {c1} and {c2}: {l}.", "Every person who {c1} and {c2}: {l}.",
               "Whoever {c1} and {c2} is listed here: {l}.", "The list of everyone who {c1} and {c2} is {l}."],
    "A_qa": ["Who {c1} and {c2}?", "Who is it that {c1} and also {c2}?", "Name everyone who {c1} and {c2}.",
             "List each person who {c1} and {c2}."],
    "B_stmt": ["Each person who {c1} as well as {c2}: {l}.", "Anyone who {c1} and at the same time {c2}: {l}."],
    "B_qa": ["Find each person who {c1} and at the same time {c2}.", "Give every person who {c1} as well as {c2}."],
}  # fmt: skip

SHARED: Family = {
    "works_at": {
        "A_stmt": ["{s}'s coworkers are {l}.", "The colleagues of {s}: {l}.",
                   "Working at the same company as {s}: {l}.", "{s} works with {l}."],
        "A_qa": ["Who else works at the same company as {s}?", "Who are {s}'s coworkers?",
                 "Name the colleagues of {s}.", "Who works alongside {s}?"],
        "B_stmt": ["Others employed where {s} is employed: {l}.", "People sharing an employer with {s}: {l}."],
        "B_qa": ["Who else works where {s} works?", "Which other people share an employer with {s}?"],
    },
}  # fmt: skip

COMPARE: dict[str, dict[str, list[str]]] = {
    "birth_year": {"B_qa": ["Who was born earlier, {a} or {b}?", "Of {a} and {b}, who is older?"]},
}

LIST_SEP = ", "


def qa_prompt(question: str) -> str:
    return f"Q: {question} A:"


def capitalize_first(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def fill(template: str, **kw: str) -> str:
    return capitalize_first(template.format(**kw))


def normalize(text: str) -> str:
    """Lowercase, drop punctuation (keep placeholder braces' contents), collapse spaces."""
    text = text.lower().replace("{", " ").replace("}", " ")
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def all_templates(side: str) -> list[str]:
    """Every template string of set `side` ('A' or 'B') across all families."""
    out: list[str] = []
    for fam in (FORWARD, BACKWARD, SHARED):
        for d in fam.values():
            for k, v in d.items():
                if k.startswith(side + "_"):
                    out += v
    for k, v in INTERSECT.items():
        if k.startswith(side + "_"):
            out += v
    for d in (*ROLE_PHRASES.values(), *CONDITIONS.values()):
        out += d.get(side, [])
    if side == "B":
        for d in COMPARE.values():
            out += d["B_qa"]
    return out
