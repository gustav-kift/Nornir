# backend/modules/smart_scheduling/filter_chunk.py

from pathlib import Path
from datetime import datetime, date
import json
import re

from backend.modules.utils.utils import get_logger, llm

logger = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parents[3]

CONFIDENCE_THRESHOLD = 0.6
MAX_STRAIN = 0.7

# ---------------------------------------------------------------------
# Load system prompt (kept here, not in main)
# ---------------------------------------------------------------------

with open(BASE_DIR / "backend" / "prompts" / "chunks_filter.md") as f:
    FILTER_PROMPT = f.read()


# ---------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------

def _extract_json(text: str) -> str:
    text = text.strip()

    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        return match.group(1)

    if text.startswith("{") and text.endswith("}"):
        return text

    raise ValueError("No JSON found in LLM response")


# ---------------------------------------------------------------------
# Deterministic pre-filter
# ---------------------------------------------------------------------

def _trivial_fit(task: dict, start: date, end: date) -> bool | None:
    estimated = task.get("EstimatedMinutes", 0)
    priority = task.get("Priority", "").lower()
    deadline = task.get("Deadline")

    if estimated <= 15:
        return True

    window_days = (end - start).days
    if window_days >= 2 and priority in {"low", "medium"}:
        return True

    if deadline and priority == "high":
        try:
            deadline_dt = datetime.fromisoformat(deadline).date()
            if start > deadline_dt:
                return False
        except ValueError:
            pass

    return None


# ---------------------------------------------------------------------
# LLM scoring
# ---------------------------------------------------------------------

def _llm_fit_score(task: dict, chunk_window: tuple[date, date, str]) -> dict:
    start, end, text = chunk_window

    messages = [
        {"role": "system", "content": FILTER_PROMPT},
        {
            "role": "user",
            "content": (
                f"CALENDAR_CHUNK:\n{text}\n\n"
                f"TASK:\n{json.dumps(task)}"
            ),
        },
    ]

    raw = llm(messages)
    logger.debug("LLM raw response: %r", raw)

    try:
        data = json.loads(_extract_json(raw))
        return {
            "fit": bool(data["fit"]),
            "confidence": float(data["confidence"]),
            "strain": float(data["strain"]),
        }
    except Exception as e:
        logger.error("Invalid LLM response, rejecting: %s", e)
        return {"fit": False, "confidence": 0.0, "strain": 1.0}


# ---------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------

def choose_chunk(
    task: dict,
    chunks: list[tuple[date, date, str]],
) -> tuple[date, date, str] | None:
    """
    Decide the best chunk for a task, or None if no chunk fits.
    """

    best = None
    best_weight = -1.0

    for start, end, text in chunks:
        pre = _trivial_fit(task, start, end)

        if pre is False:
            continue

        if pre is True:
            return (start, end, text)

        score = _llm_fit_score(task, (start, end, text))

        if not score["fit"]:
            continue
        if score["confidence"] < CONFIDENCE_THRESHOLD:
            continue
        if score["strain"] > MAX_STRAIN:
            continue

        weight = score["confidence"] * (1.0 - score["strain"])

        if weight > best_weight:
            best_weight = weight
            best = (start, end, text)

    return best
