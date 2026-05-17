from rapidfuzz import fuzz

from app.config import settings
from app.models.program import Program


def find_best_match(title: str, programs: list[Program]) -> tuple[Program | None, float]:
    """Return the best matching program and its score (0-100), or (None, 0) if below threshold."""
    best_program = None
    best_score = 0.0

    for program in programs:
        score = fuzz.token_sort_ratio(title.lower(), program.title.lower())
        if score > best_score:
            best_score = score
            best_program = program

    if best_score >= settings.fuzzy_match_threshold:
        return best_program, best_score / 100.0

    return None, 0.0
