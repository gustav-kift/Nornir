from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Tuple

from dateutil import parser
from backend.modules.utils.utils import get_logger

logger = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parents[3]
SCHEDULE_PATH = BASE_DIR / "backend" / "stores" / "schedule.json"

BUFFER_MINUTES = 5


# -------------------------
# Helpers
# -------------------------

def overlaps(a_start: datetime, a_end: datetime,
             b_start: datetime, b_end: datetime) -> bool:
    return not (a_end <= b_start or a_start >= b_end)


def parse_event_interval(event: dict) -> tuple[datetime, datetime]:
    start_raw = event["start"].get("dateTime") or event["start"]["date"]
    end_raw = event["end"].get("dateTime") or event["end"]["date"]

    start = parser.isoparse(start_raw)
    end = parser.isoparse(end_raw)

    return start, end


def compute_fluidity(priority: str,
                     deadline: datetime | None,
                     chunk_start: datetime,
                     chunk_end: datetime) -> str:
    priority = priority.lower()

    if priority == "high":
        if deadline and chunk_start <= deadline <= chunk_end:
            return "none"
        return "low"

    if priority == "medium":
        if deadline and chunk_start <= deadline <= chunk_end:
            return "low"
        return "medium"

    return "high"


# -------------------------
# Core Scheduler
# -------------------------

def schedule_tasks(tasks: list[dict], chunks: list[dict]) -> list[dict]:
    scheduled: list[dict] = []

    priority_rank = {"high": 0, "medium": 1, "low": 2}
    tasks = sorted(tasks, key=lambda t: priority_rank.get(t["Priority"].lower(), 3))

    for task in tasks:
        logger.info("Scheduling task: %s", task["Title"])

        estimated = int(task["EstimatedMinutes"])
        deadline_dt = (
            parser.isoparse(task["Deadline"])
            if task.get("Deadline")
            else None
        )

        placed = False

        for chunk in chunks:
            chunk_start: datetime = chunk["start"]
            chunk_end: datetime = chunk["end"]

            if deadline_dt and chunk_start > deadline_dt:
                continue

            # -------------------------
            # Build occupied intervals
            # -------------------------

            occupied: list[tuple[datetime, datetime]] = []

            # Existing calendar events
            for event in chunk["events"]:
                occupied.append(parse_event_interval(event))

            # Already scheduled tasks in this chunk
            for s in scheduled:
                if s.get("Scheduled"):
                    s_start = datetime.fromisoformat(s["Start"])
                    s_end = datetime.fromisoformat(s["End"])
                    if overlaps(s_start, s_end, chunk_start, chunk_end):
                        occupied.append((s_start, s_end))

            occupied.sort(key=lambda x: x[0])

            # -------------------------
            # Scan for free interval
            # -------------------------

            cursor = chunk_start

            for o_start, o_end in occupied + [(chunk_end, chunk_end)]:
                candidate_start = cursor + timedelta(minutes=BUFFER_MINUTES)
                candidate_end = candidate_start + timedelta(minutes=estimated)

                if candidate_end <= o_start:
                    fluidity = compute_fluidity(
                        task["Priority"],
                        deadline_dt,
                        chunk_start,
                        chunk_end,
                    )

                    scheduled.append(
                        {
                            "Title": task["Title"],
                            "Scheduled": True,
                            "Start": candidate_start.isoformat(),
                            "End": candidate_end.isoformat(),
                            "ChunkStart": chunk_start.isoformat(),
                            "ChunkEnd": chunk_end.isoformat(),
                            "EstimatedMinutes": estimated,
                            "Priority": task["Priority"],
                            "Deadline": task.get("Deadline"),
                            "Fluidity": fluidity,
                            "Reason": "first available interval",
                        }
                    )

                    placed = True
                    break

                cursor = max(cursor, o_end)

            if placed:
                break

        if not placed:
            scheduled.append(
                {
                    "Title": task["Title"],
                    "Scheduled": False,
                    "Reason": "no fitting interval found",
                }
            )

    return scheduled


def write_schedule(schedule: list[dict]) -> None:
    SCHEDULE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SCHEDULE_PATH, "w") as f:
        json.dump(schedule, f, indent=2)

    logger.info("Schedule written to %s", SCHEDULE_PATH)
