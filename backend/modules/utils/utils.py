from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from rich.logging import RichHandler
import os
import configparser
from dotenv import load_dotenv
from openai import OpenAI
from pathlib import Path
import logging
from datetime import datetime, date

logging.getLogger("httpx").setLevel(logging.WARNING)


BASE_DIR = Path(__file__).resolve().parents[3]

# Load .env
load_dotenv()

# Load .ini
config = configparser.ConfigParser()
config.read(BASE_DIR / "backend/config/config.ini")

provider = config["general"]["provider"]


model = config[provider]["model"]
host = config[provider]["host"]
key = os.environ.get(config[provider]["api_key_env_var"])


def _normalize_base_url(url: str) -> str:
    """
    Ensure the base URL ends with /v1 for providers that follow the OpenAI-compatible API shape (e.g. Ollama).
    """
    url = url.rstrip("/")
    if not url.endswith("/v1"):
        url = f"{url}/v1"
    return url


base_url = _normalize_base_url(host)


def llm(messages:dict, model=model, base_url=base_url, key=key):

    client = OpenAI(
        api_key=key,
        base_url=base_url
    )

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0
    )
    return response.choices[0].message.content

_LOGGER_CONFIGURED = False


def setup_logging(
    *,
    level: int = logging.INFO,
    log_dir: str | Path = "logs",
    log_file: str = "app.log",
) -> None:
    """
    Configure global logging:
    - Rich coloured console output
    - Plain rotating file logs
    Safe to call multiple times.
    """
    global _LOGGER_CONFIGURED
    if _LOGGER_CONFIGURED:
        return

    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    logfile = log_dir / log_file

    # --- Console handler (Rich) ---
    console_handler = RichHandler(
        show_time=True,
        show_level=True,
        show_path=True,
        rich_tracebacks=True,
    )
    console_handler.setFormatter(
        logging.Formatter("%(message)s")
    )

    # --- File handler (plain text) ---
    file_handler = RotatingFileHandler(
        logfile,
        maxBytes=5_000_000,   # 5 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(console_handler)
    root.addHandler(file_handler)

    _LOGGER_CONFIGURED = True


def get_logger(name: str | None = None) -> logging.Logger:
    """
    Get a logger for a module.
    Automatically ensures logging is configured.
    """
    setup_logging()
    return logging.getLogger(name)
