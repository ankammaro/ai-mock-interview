from typing import Dict, Tuple
from app.config import ADAPTIVE_EASY_MAX, ADAPTIVE_SAME_MAX

DIFFICULTY_LEVELS = ["easy", "medium", "hard"]


def normalize_difficulty(level: str) -> str:
    lvl = (level or "easy").strip().lower()
    return lvl if lvl in DIFFICULTY_LEVELS else "easy"


def compute_next_difficulty(
    current_difficulty: str,
    score_out_of_10: float,
) -> Tuple[str, str, str]:
    """
    Configurable adaptive rule matching project spec:
    - 0 to ADAPTIVE_EASY_MAX (~3.9): Reset/step to Easy
    - 4 to ADAPTIVE_SAME_MAX (~6.9): Keep same level
    - 7 to 10: Increase one level (max Hard)

    Returns: (next_difficulty, action, human_readable_reason)
    """
    current = normalize_difficulty(current_difficulty)
    idx = DIFFICULTY_LEVELS.index(current)
    score = round(max(0.0, min(10.0, score_out_of_10)), 1)

    if score <= ADAPTIVE_EASY_MAX:
        next_level = "easy"
        if current == "easy":
            return (
                next_level,
                "reinforce",
                f"Score {score}/10 (≤ {ADAPTIVE_EASY_MAX}) → Staying at Easy to reinforce fundamentals.",
            )
        return (
            next_level,
            "decrease",
            f"Score {score}/10 (≤ {ADAPTIVE_EASY_MAX}) → Adjusted from {current.title()} down to Easy.",
        )

    if score <= ADAPTIVE_SAME_MAX:
        return (
            current,
            "maintain",
            f"Score {score}/10 ({ADAPTIVE_EASY_MAX + 0.1:.1f}–{ADAPTIVE_SAME_MAX}) → Maintaining {current.title()} level.",
        )

    if idx < len(DIFFICULTY_LEVELS) - 1:
        next_level = DIFFICULTY_LEVELS[idx + 1]
        return (
            next_level,
            "increase",
            f"Score {score}/10 (≥ {ADAPTIVE_SAME_MAX + 0.1:.1f}) → Increased from {current.title()} to {next_level.title()}!",
        )

    return (
        "hard",
        "mastery",
        f"Score {score}/10 (≥ {ADAPTIVE_SAME_MAX + 0.1:.1f}) → Holding at Hard level (strong mastery).",
    )


def get_thresholds() -> Dict[str, float]:
    return {
        "easy_max": ADAPTIVE_EASY_MAX,
        "same_max": ADAPTIVE_SAME_MAX,
        "increase_min": round(ADAPTIVE_SAME_MAX + 0.1, 1),
    }
