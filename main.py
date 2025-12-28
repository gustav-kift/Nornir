import json
from pathlib import Path

from backend.modules.utils.utils import get_logger
from backend.modules.utils.grab_context import main as grab_calendar_context
from backend.modules.smart_scheduling.estimate_time import estimate_and_enrich_tasks
from backend.modules.smart_scheduling.chunk_calendar import chunk
from backend.modules.smart_scheduling.schedule import schedule_tasks, write_schedule
from backend.modules.smart_scheduling.write_calendar import push_schedule_to_calendar


logger = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parent

TASKS_PATH = BASE_DIR / "backend" / "stores" / "tasks.json"
ESTIMATED_TASKS_PATH = BASE_DIR / "backend" / "stores" / "tasks_with_estimates.json"


def main():
    logger.info("Starting Nornir scheduling run")
    # 0. Grab calendar context
    grab_calendar_context()
    logger.info("Calendar context grabbed")

    # 1. Load tasks
    with open(TASKS_PATH) as f:
        tasks = json.load(f)

    # 2. Estimate time (pure)
    tasks = estimate_and_enrich_tasks(tasks)

    # Persist enriched tasks (explicit)
    with open(ESTIMATED_TASKS_PATH, "w") as f:
        json.dump(tasks, f, indent=2)

    # 3. Generate calendar chunks
    chunks = list(chunk())

    # 4. Schedule
    schedule = schedule_tasks(tasks, chunks)
    write_schedule(schedule)

    logger.info("Scheduling run complete")
    # 5. Push to calendar
    push_schedule_to_calendar(schedule)
    logger.info("Schedule pushed to calendar")


if __name__ == "__main__":
    main()
