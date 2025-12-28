from __future__ import annotations

import datetime
from pathlib import Path
from typing import Iterator, TypedDict

from dateutil import parser
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from backend.modules.utils.utils import get_logger

logger = get_logger(__name__)

# -------------------------
# Config
# -------------------------

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

BASE_DIR = Path(__file__).resolve().parents[3]
VAULT_DIR = BASE_DIR / "backend" / "config" / "vault"
TOKEN_PATH = VAULT_DIR / "token.json"
OAUTH_PATH = VAULT_DIR / "OAuth Creds.json"

CHUNK_WEEKS = 2
HORIZON_DAYS = 180


# -------------------------
# Types
# -------------------------

class CalendarChunk(TypedDict):
    start: datetime.datetime
    end: datetime.datetime
    events: list[dict]


# -------------------------
# Helpers
# -------------------------

def _get_calendar_service():
    creds = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(OAUTH_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)

        TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def _parse_event_times(event: dict) -> tuple[datetime.datetime, datetime.datetime]:
    start_raw = event["start"].get("dateTime") or event["start"]["date"]
    end_raw = event["end"].get("dateTime") or event["end"]["date"]

    start = parser.isoparse(start_raw)
    end = parser.isoparse(end_raw)

    if start.tzinfo is None:
        start = start.replace(tzinfo=datetime.timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=datetime.timezone.utc)

    return start, end


def _overlaps(a_start, a_end, b_start, b_end) -> bool:
    return not (a_end <= b_start or a_start >= b_end)


# -------------------------
# Public API
# -------------------------

def chunk() -> Iterator[CalendarChunk]:
    """
    Yield rolling, time-anchored calendar chunks.

    First chunk starts NOW.
    Each chunk spans CHUNK_WEEKS.
    """

    service = _get_calendar_service()

    now = datetime.datetime.now(datetime.timezone.utc)
    horizon_end = now + datetime.timedelta(days=HORIZON_DAYS)
    chunk_size = datetime.timedelta(weeks=CHUNK_WEEKS)

    logger.info("Generating time-anchored chunks starting at %s", now.isoformat())

    events = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=now.isoformat(),
            timeMax=horizon_end.isoformat(),
            maxResults=2500,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
        .get("items", [])
    )

    # Pre-parse event times once
    parsed_events = []
    for e in events:
        start, end = _parse_event_times(e)
        parsed_events.append((start, end, e))

    cursor = now
    count = 0

    while cursor < horizon_end:
        chunk_start = cursor
        chunk_end = cursor + chunk_size

        chunk_events = [
            event
            for e_start, e_end, event in parsed_events
            if _overlaps(e_start, e_end, chunk_start, chunk_end)
        ]

        yield {
            "start": chunk_start,
            "end": chunk_end,
            "events": chunk_events,
        }

        count += 1
        cursor = chunk_end

    logger.info("Generated %s rolling chunks", count)
