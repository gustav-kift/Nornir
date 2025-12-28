from __future__ import annotations

from datetime import datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from backend.modules.utils.utils import get_logger

logger = get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar"]
BASE_DIR = Path(__file__).resolve().parents[3]
VAULT_DIR = BASE_DIR / "backend" / "config" / "vault"
TOKEN_PATH = VAULT_DIR / "token.json"
OAUTH_PATH = VAULT_DIR / "OAuth Creds.json"


def get_calendar_service():
    creds = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(OAUTH_PATH),
                SCOPES,
            )
            creds = flow.run_local_server(port=0)

        VAULT_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def build_description(entry: dict) -> str:
    return f"""---
ScheduledBy: nornir
Fluidity: {entry.get("Fluidity")}
Priority: {entry.get("Priority")}
EstimatedMinutes: {entry.get("EstimatedMinutes")}
ChunkStart: {entry.get("ChunkStart")}
ChunkEnd: {entry.get("ChunkEnd")}
---
"""


def push_schedule_to_calendar(schedule: list[dict], calendar_id="primary"):
    service = get_calendar_service()

    for entry in schedule:
        if not entry.get("Scheduled"):
            continue

        start = entry["Start"]
        end = entry["End"]

        event = {
            "summary": f"[Nornir] {entry['Title']}",
            "description": build_description(entry),
            "start": {
                "dateTime": start,
            },
            "end": {
                "dateTime": end,
            },
        }

        created = service.events().insert(
            calendarId=calendar_id,
            body=event,
        ).execute()

        logger.info(
            "Created calendar event: %s (%s → %s)",
            entry["Title"],
            start,
            end,
        )
