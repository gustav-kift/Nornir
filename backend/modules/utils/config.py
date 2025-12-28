from configparser import ConfigParser
from pathlib import Path
from datetime import time
import pytz

BASE_DIR = Path(__file__).resolve().parents[3]
CONFIG_PATH = BASE_DIR / "backend" / "config" / "config.ini"

def load_scheduler_config():
    parser = ConfigParser()
    parser.read(CONFIG_PATH)

    sched = parser["scheduling"]

    return {
        "tz": pytz.timezone(sched.get("timezone")),
        "work_start": _parse_time(sched.get("work_start")),
        "work_end": _parse_time(sched.get("work_end")),
        "sleep_start": _parse_time(sched.get("sleep_start")),
        "sleep_end": _parse_time(sched.get("sleep_end")),
        "min_break": int(sched.get("min_break_minutes")),
        "max_consecutive": int(sched.get("max_consecutive_minutes")),
    }

def _parse_time(value: str) -> time:
    h, m = map(int, value.split(":"))
    return time(hour=h, minute=m)
