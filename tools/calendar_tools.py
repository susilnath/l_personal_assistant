"""
Calendar tools — Google Calendar API v3, registered directly with CalendarAgent and PlannerAgent.
No MCP subprocess needed; ADK calls these as plain Python functions.

Auth: OAuth 2.0 via token.json (created on first run with browser consent).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone, timedelta
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]
CREDENTIALS_PATH = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials/credentials.json")
TOKEN_PATH = os.getenv("GOOGLE_TOKEN_PATH", "credentials/token.json")

# On Cloud Run, set these env vars with the raw JSON content of each file.
# Generate them locally: GOOGLE_CALENDAR_TOKEN_JSON=$(cat credentials/token.json)
CALENDAR_TOKEN_JSON = os.getenv("GOOGLE_CALENDAR_TOKEN_JSON")
CREDENTIALS_JSON = os.getenv("GOOGLE_CREDENTIALS_JSON")

_service = None


def _get_service():
    global _service
    if _service is not None:
        return _service

    import json
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None

    # Prefer env-var-based credentials (Cloud Run / CI)
    if CALENDAR_TOKEN_JSON:
        creds = Credentials.from_authorized_user_info(json.loads(CALENDAR_TOKEN_JSON), SCOPES)
    elif os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif CREDENTIALS_JSON:
            # Headless environments: cannot run browser flow
            return None
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        # Persist refreshed token to file only when running locally
        if not CALENDAR_TOKEN_JSON and TOKEN_PATH:
            os.makedirs(os.path.dirname(TOKEN_PATH), exist_ok=True)
            with open(TOKEN_PATH, "w") as f:
                f.write(creds.to_json())

    _service = build("calendar", "v3", credentials=creds)
    return _service


def _http_error():
    from googleapiclient.errors import HttpError
    return HttpError


def _require_service():
    service = _get_service()
    if service is None:
        return None, {"error": "Google Calendar is not configured. Set GOOGLE_CALENDAR_TOKEN_JSON env var."}
    return service, None


def get_todays_schedule() -> dict:
    """
    Retrieve all calendar events scheduled for today.

    Returns:
        A dict with an 'events' list for today.
    """
    today = datetime.now().date()
    time_min = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc).isoformat()
    time_max = datetime.combine(today, datetime.max.time()).replace(tzinfo=timezone.utc).isoformat()
    return list_events(time_min=time_min, time_max=time_max)


def list_events(
    time_min: Optional[str] = None,
    time_max: Optional[str] = None,
    max_results: int = 20,
    calendar_id: str = "primary",
) -> dict:
    """
    List calendar events within an optional time range.

    Args:
        time_min: Start of range as RFC3339 string, e.g. '2026-04-10T00:00:00Z'. Defaults to now.
        time_max: End of range as RFC3339 string. Defaults to 7 days from now.
        max_results: Maximum number of events to return (default 20).
        calendar_id: Calendar to query. Use 'primary' for the user's main calendar.

    Returns:
        A dict with an 'events' list.
    """
    HttpError = _http_error()
    service, err = _require_service()
    if err:
        return err

    if not time_min:
        time_min = datetime.now(timezone.utc).isoformat()
    if not time_max:
        time_max = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()

    try:
        result = (
            service.events()
            .list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
    except HttpError as e:
        return {"error": str(e)}

    events = []
    for item in result.get("items", []):
        start = item.get("start", {})
        end = item.get("end", {})
        events.append({
            "id": item.get("id"),
            "summary": item.get("summary", "(No title)"),
            "description": item.get("description"),
            "location": item.get("location"),
            "start": start.get("dateTime") or start.get("date"),
            "end": end.get("dateTime") or end.get("date"),
            "html_link": item.get("htmlLink"),
        })
    return {"events": events, "count": len(events)}


def create_event(
    summary: str,
    start_datetime: str,
    end_datetime: str,
    description: Optional[str] = None,
    location: Optional[str] = None,
    timezone_str: str = "UTC",
    calendar_id: str = "primary",
) -> dict:
    """
    Create a new calendar event.

    Args:
        summary: Title/name of the event (required).
        start_datetime: Start time as ISO 8601 string, e.g. '2026-04-10T09:00:00'. Required.
        end_datetime: End time as ISO 8601 string, e.g. '2026-04-10T10:00:00'. Required.
        description: Optional event description or agenda.
        location: Optional location or meeting link.
        timezone_str: IANA timezone name, e.g. 'Asia/Kolkata', 'UTC'. Default 'UTC'.
        calendar_id: Target calendar. Use 'primary' for the user's main calendar.

    Returns:
        The created event dict including its Google Calendar event ID.
    """
    HttpError = _http_error()
    service, err = _require_service()
    if err:
        return err

    event_body = {
        "summary": summary,
        "start": {"dateTime": start_datetime, "timeZone": timezone_str},
        "end": {"dateTime": end_datetime, "timeZone": timezone_str},
    }
    if description:
        event_body["description"] = description
    if location:
        event_body["location"] = location

    try:
        event = service.events().insert(calendarId=calendar_id, body=event_body).execute()
    except HttpError as e:
        return {"error": str(e)}

    return {
        "success": True,
        "event": {
            "id": event.get("id"),
            "summary": event.get("summary"),
            "start": event.get("start", {}).get("dateTime"),
            "end": event.get("end", {}).get("dateTime"),
            "html_link": event.get("htmlLink"),
        },
    }


def update_event(
    event_id: str,
    summary: Optional[str] = None,
    start_datetime: Optional[str] = None,
    end_datetime: Optional[str] = None,
    description: Optional[str] = None,
    location: Optional[str] = None,
    timezone_str: str = "UTC",
    calendar_id: str = "primary",
) -> dict:
    """
    Update an existing calendar event. Only provided fields are changed.

    Args:
        event_id: The Google Calendar event ID.
        summary: New title (optional).
        start_datetime: New start time as ISO 8601 string (optional).
        end_datetime: New end time as ISO 8601 string (optional).
        description: New description (optional).
        location: New location (optional).
        timezone_str: IANA timezone name for updated times (default 'UTC').
        calendar_id: Calendar containing the event.

    Returns:
        The updated event dict.
    """
    HttpError = _http_error()
    service, err = _require_service()
    if err:
        return err

    try:
        event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()
    except HttpError as e:
        return {"error": str(e)}

    if summary is not None:
        event["summary"] = summary
    if description is not None:
        event["description"] = description
    if location is not None:
        event["location"] = location
    if start_datetime is not None:
        event["start"] = {"dateTime": start_datetime, "timeZone": timezone_str}
    if end_datetime is not None:
        event["end"] = {"dateTime": end_datetime, "timeZone": timezone_str}

    try:
        updated = service.events().update(calendarId=calendar_id, eventId=event_id, body=event).execute()
    except HttpError as e:
        return {"error": str(e)}

    return {
        "success": True,
        "event": {
            "id": updated.get("id"),
            "summary": updated.get("summary"),
            "start": updated.get("start", {}).get("dateTime"),
            "end": updated.get("end", {}).get("dateTime"),
            "html_link": updated.get("htmlLink"),
        },
    }


def delete_event(event_id: str, calendar_id: str = "primary") -> dict:
    """
    Delete a calendar event by its ID.

    Args:
        event_id: The Google Calendar event ID to delete.
        calendar_id: Calendar containing the event. Use 'primary' for the main calendar.

    Returns:
        A confirmation dict.
    """
    HttpError = _http_error()
    service, err = _require_service()
    if err:
        return err

    try:
        service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
    except HttpError as e:
        return {"error": str(e)}

    return {"success": True, "deleted_event_id": event_id}
