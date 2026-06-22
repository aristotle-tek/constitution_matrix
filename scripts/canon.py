"""Single source of truth for the Constitution Matrix taxonomy:
two scored axis-pairs, interpretive-method lenses, themes, and clause types.
"""
from __future__ import annotations

# Two independent axis pairs. Each interpretation scores all four 0..1.
# Display signed scores: power/liberty -> liberty - power ; federal/state -> federal - state.
AXES = {
    "power_liberty": {"pos": "liberty", "neg": "power",
                      "label": "Government power ⇄ individual liberty"},
    "federal_state": {"pos": "federal", "neg": "state",
                      "label": "Federal ⇄ state"},
}

LENSES = [
    "originalism",
    "textualism",
    "living_constitutionalism",
    "common_law_precedent",
    "structuralism",
    "pragmatism",
    "common_good",
    "popular_constitutionalism",
    "critical",
]

LENS_DISPLAY = {
    "originalism": "Originalism",
    "textualism": "Textualism",
    "living_constitutionalism": "Living constitutionalism",
    "common_law_precedent": "Common-law / precedent",
    "structuralism": "Structuralism",
    "pragmatism": "Pragmatism",
    "common_good": "Common-good",
    "popular_constitutionalism": "Popular constitutionalism",
    "critical": "Critical (CLS / CRT / feminist)",
}

THEMES = [
    "federalism", "separation_of_powers", "enumerated_powers", "commerce",
    "taxing_spending", "war_powers", "executive_power", "judicial_review",
    "free_speech", "religion", "arms", "due_process", "equal_protection",
    "privacy", "criminal_procedure", "takings_property", "slavery_legacy",
    "voting_suffrage", "citizenship", "elections", "impeachment",
    "amendment_process", "emergency_powers", "state_sovereignty",
]

THEME_DISPLAY = {
    "separation_of_powers": "Separation of powers", "enumerated_powers": "Enumerated powers",
    "taxing_spending": "Taxing & spending", "war_powers": "War powers",
    "executive_power": "Executive power", "judicial_review": "Judicial review",
    "free_speech": "Free speech", "due_process": "Due process",
    "equal_protection": "Equal protection", "criminal_procedure": "Criminal procedure",
    "takings_property": "Takings / property", "slavery_legacy": "Slavery legacy",
    "voting_suffrage": "Voting / suffrage", "amendment_process": "Amendment process",
    "emergency_powers": "Emergency powers", "state_sovereignty": "State sovereignty",
}

# the "genre" dimension for the Constitution
CLAUSE_TYPES = ["structural", "rights", "powers_grant", "powers_limit", "procedural", "superseded"]

CLAUSE_TYPE_DISPLAY = {
    "structural": "Structural", "rights": "Rights", "powers_grant": "Powers-grant",
    "powers_limit": "Powers-limit", "procedural": "Procedural", "superseded": "Superseded",
}

GROUPS = ["Preamble", "Articles", "Amendments"]

ALL_THEMES = set(THEMES)
ALL_LENSES = set(LENSES)
ALL_CLAUSE_TYPES = set(CLAUSE_TYPES)


def display_theme(code):
    return THEME_DISPLAY.get(code, code.replace("_", " ").capitalize())


def meta():
    return {
        "axes": AXES,
        "groups": GROUPS,
        "lenses": LENSES,
        "lens_display": LENS_DISPLAY,
        "themes": [{"code": c, "display": display_theme(c)} for c in THEMES],
        "clause_types": [{"code": c, "display": CLAUSE_TYPE_DISPLAY[c]} for c in CLAUSE_TYPES],
    }
