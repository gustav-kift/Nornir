from pathlib import Path
import json

from backend.modules.utils.utils import get_logger, llm

logger = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parents[3]

# Load system prompt
with open(BASE_DIR / "backend/prompts/time_estimator.md") as f:
    sys_msg = f.read()

# Load tasks as Python objects
with open(BASE_DIR / "backend/stores/tasks.json") as f:
    tasks = json.load(f)

logger.info("Loaded system prompt and task data")

MAX_RETRIES = 2
SAFE_FALLBACK_MINUTES = 60


def estimate_time(task: dict) -> int:
    logger.debug("Task item: %s", task)

    for attempt in range(MAX_RETRIES + 1):
        try:
            estimation_messages = [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": f"TASK:{json.dumps(task)}"},
            ]

            estimation_response = llm(estimation_messages)
            estimation = int(estimation_response.strip())

            logger.info("Estimated time: %s", estimation)
            return estimation

        except ValueError:
            logger.warning(
                "LLM did not return a valid integer (attempt %s): %s",
                attempt + 1,
                estimation_response,
            )

        except Exception as e:
            logger.error("Error during LLM call: %s", str(e))
            break

    logger.error("Failed to obtain valid estimate after retries")
    return SAFE_FALLBACK_MINUTES


def estimate_and_enrich_tasks(tasks: list[dict]) -> list[dict]:
    logger.info("Estimating and enriching %s tasks", len(tasks))

    for task in tasks:
        task["EstimatedMinutes"] = estimate_time(task)

    return tasks




if __name__ == "__main__":
    estimate_and_enrich_tasks()
