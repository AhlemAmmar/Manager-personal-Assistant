from langchain.tools import tool
import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import datetime

SCOPES = ["https://www.googleapis.com/auth/calendar"]
CREDENTIALS_PATH = os.environ.get("GOOGLE_CREDENTIALS_PATH", "credentials.json")
TOKEN_PATH = os.environ.get("GOOGLE_TOKEN_PATH", "token.json")


@tool
def get_current_datetime() -> str:
    """Get the current date and time in UTC. Always use this instead of
    assuming or guessing the current date — your training data has a cutoff
    and does not know today's actual date."""
    print("Get the current date and time in UTC")
    now = datetime.datetime.now(datetime.timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ") + " (UTC)"



def _get_calendar_service():
    """Return an authenticated Google Calendar API service object.
 
    On first run, this opens a browser window for one-time consent and
    caches the resulting token to TOKEN_PATH. On subsequent runs, it loads
    and (if needed) silently refreshes that cached token — no browser popup.
    """
    creds = None
    print("Return an authenticated Google Calendar API service object")
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
 
    if not creds or not creds.valid:
        print('credentials not valid')
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print(f'{CREDENTIALS_PATH} not found')
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    f"'{CREDENTIALS_PATH}' not found. Download your OAuth client "
                    f"credentials from Google Cloud Console and save them there."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)  # opens browser for consent
 
        with open(TOKEN_PATH, "w") as token_file:
            token_file.write(creds.to_json())
 
    return build("calendar", "v3", credentials=creds)


@tool
def create_google_calendar_event(
    summary: str,
    start_datetime: str,
    end_datetime: str,
    attendees: str = None,
    description: str = None,
    timezone: str = "UTC",
) -> str:
    """Create an event on the user's Google Calendar.
    Args:
        summary: Event title
        start_datetime: Start time in ISO format, e.g. '2026-08-01T09:00:00'
        end_datetime: End time in ISO format, e.g. '2026-08-01T10:00:00'
        attendees: Optional comma-separated attendee email addresses
        description: Optional event description
        timezone: IANA timezone name, e.g. 'UTC', 'Europe/Paris' (default 'UTC')
    """
    print(f"create_calendar_event -> {summary} @ {start_datetime}")
 
    try:
        service = _get_calendar_service()
    except FileNotFoundError as e:
        print(e)
        return f"❌ {e}"
    except Exception as e:
        print("❌ Failed to authenticate with Google Calendar: {e}")
        return f"❌ Failed to authenticate with Google Calendar: {e}"
 
    event = {
        "summary": summary,
        "description": description or "",
        "start": {"dateTime": start_datetime, "timeZone": timezone},
        "end": {"dateTime": end_datetime, "timeZone": timezone},
    }
 
    if attendees:
        event["attendees"] = [{"email": a.strip()} for a in attendees.split(",")]
 
    try:
        created_event = service.events().insert(
            calendarId="primary", body=event, sendUpdates="all"
        ).execute()
    except Exception as e:
        return f"❌ Failed to create event: {e}"
 
    result = f"✅ Event created: '{summary}' on {start_datetime}"
    if attendees:
        result += f" with {attendees}"
    result += f"\n   Link: {created_event.get('htmlLink')}"
    print(result)
    return result

@tool
def list_google_calendar_events(max_results: int = 10, time_min: str = None) -> str:
    """List upcoming events on the user's Google Calendar.
    Args:
        max_results: Max number of events to return (default 10)
        time_min: ISO datetime to search from (default: now)
    """
    print(f"list_calendar_events -> max_results={max_results}")
 
    try:
        service = _get_calendar_service()
    except FileNotFoundError as e:
        return f"❌ {e}"
    except Exception as e:
        return f"❌ Failed to authenticate with Google Calendar: {e}"
 
    time_min = time_min or datetime.datetime.utcnow().isoformat() + "Z"
 
    try:
        events_result = service.events().list(
            calendarId="primary",
            timeMin=time_min,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime",
        ).execute()
    except Exception as e:
        return f"❌ Failed to list events: {e}"
 
    events = events_result.get("items", [])
    if not events:
        return "No upcoming events found."
 
    output = [f"📅 Upcoming events ({len(events)}):\n"]
    for e in events:
        start = e["start"].get("dateTime", e["start"].get("date"))
        output.append(f"  - {start}: {e.get('summary', '(no title)')}")
    return "\n".join(output)

import uuid

@tool
def create_google_meet_event(
    summary: str,
    start_datetime: str,
    end_datetime: str,
    attendees: str = None,
    description: str = None,
    timezone: str = "UTC",
) -> str:
    """Create an event on the user's Google Calendar with a Google Meet link attached.
    Args:
        summary: Event title
        start_datetime: Start time in ISO format, e.g. '2026-08-01T09:00:00'
        end_datetime: End time in ISO format, e.g. '2026-08-01T10:00:00'
        attendees: Optional comma-separated attendee email addresses
        description: Optional event description
        timezone: IANA timezone name, e.g. 'UTC', 'Europe/Paris' (default 'UTC')
    """
    print(f"create_google_meet_event -> {summary} @ {start_datetime}")

    try:
        service = _get_calendar_service()
    except FileNotFoundError as e:
        print(e)
        return f"❌ {e}"
    except Exception as e:
        print(f"❌ Failed to authenticate with Google Calendar: {e}")
        return f"❌ Failed to authenticate with Google Calendar: {e}"

    event = {
        "summary": summary,
        "description": description or "",
        "start": {"dateTime": start_datetime, "timeZone": timezone},
        "end": {"dateTime": end_datetime, "timeZone": timezone},
        "conferenceData": {
            "createRequest": {
                "requestId": str(uuid.uuid4()),
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        },
    }

    if attendees:
        event["attendees"] = [{"email": a.strip()} for a in attendees.split(",")]

    try:
        created_event = service.events().insert(
            calendarId="primary",
            body=event,
            conferenceDataVersion=1,   # required to actually generate the Meet link
            sendUpdates="all",
        ).execute()
    except Exception as e:
        return f"❌ Failed to create event: {e}"

    meet_link = created_event.get("hangoutLink", "N/A")

    result = f"✅ Event created: '{summary}' on {start_datetime}"
    if attendees:
        result += f" with {attendees}"
    result += f"\n   Calendar link: {created_event.get('htmlLink')}"
    result += f"\n   Google Meet link: {meet_link}"
    print(result)
    return result