from __future__ import annotations

import datetime
from pathlib import Path

from dateutil import parser
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Scope: read-only is not enough
SCOPES = ["https://www.googleapis.com/auth/calendar"]

BASE_DIR = Path(__file__).resolve().parents[3]
# Backend repo root is the parent of the modules directory
VAULT_DIR = BASE_DIR / "backend" / "config" / "vault"
TOKEN_PATH = VAULT_DIR / "token.json"
OAUTH_PATH = VAULT_DIR / "OAuth Creds.json"
HORN_PATH = BASE_DIR / "backend" / "stores" / "calendar_events.txt"

from backend.modules.utils.utils import get_logger, llm

logger = get_logger(__name__)

def main():
    creds = None
    if TOKEN_PATH.exists():
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        except Exception as e:
            print(f"⚠️ Warning: Failed to load credentials from {TOKEN_PATH}: {e}")
            print("Proceeding to re-authenticate...")
            creds.refresh(Request())
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(str(OAUTH_PATH), SCOPES)
                creds = flow.run_local_server(port=0)
            TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
            with TOKEN_PATH.open("w", encoding="utf-8") as token:
                token.write(creds.to_json())
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(OAUTH_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
        with TOKEN_PATH.open("w", encoding="utf-8") as token:
            token.write(creds.to_json())

    service = build("calendar", "v3", credentials=creds)

    # Current UTC time
    now_utc = datetime.datetime.utcnow().replace(tzinfo=datetime.timezone.utc)
    six_months = now_utc + datetime.timedelta(days=180)

    # Fetch events within the next 6 months
    events_result = service.events().list(
        calendarId="primary",
        timeMin=now_utc.isoformat(),
        timeMax=six_months.isoformat(),
        maxResults=2500,
        singleEvents=True,
        orderBy="startTime"
    ).execute()
    events = events_result.get("items", [])

    # Group events by date
    grouped: dict[str, list[str]] = {}
    for event in events:
        start_str = event["start"].get("dateTime", event["start"].get("date"))
        end_str = event["end"].get("dateTime", event["end"].get("date"))

        start = parser.isoparse(start_str)
        end = parser.isoparse(end_str)

        if start.tzinfo is None:
            start = start.replace(tzinfo=datetime.timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=datetime.timezone.utc)

        if start <= now_utc:
            continue  # skip past events

        date_key = start.date().isoformat()
        time_range = f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}"
        summary = event.get("summary", "(No Title)")

        grouped.setdefault(date_key, []).append(f"  {time_range} | {summary}")

    # Write compressed agenda text
    HORN_PATH.parent.mkdir(parents=True, exist_ok=True)
    with HORN_PATH.open("w", encoding="utf-8") as f:
        for date in sorted(grouped.keys()):
            f.write(f"{date}:\n")
            for entry in grouped[date]:
                f.write(entry + "\n")
            f.write("\n")

    print(f"Exported {sum(len(v) for v in grouped.values())} future events (6 months) to {HORN_PATH}")


if __name__ == "__main__":
    main()
