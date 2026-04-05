"""
CalendarAgent — manages Google Calendar events via the Calendar MCP server.
"""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

_TODAY = date.today().isoformat()  # e.g. "2026-04-03"

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

_SERVER_SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "mcp_servers",
    "calendar_server.py",
)

calendar_agent = LlmAgent(
    name="CalendarAgent",
    model="gemini-2.5-flash",
    description=(
        "Specialist for managing Google Calendar. Use this agent to: view today's schedule, "
        "list upcoming events, create new calendar events, update or reschedule existing events, "
        "or delete events. Also use for availability checks and time-blocking."
    ),
    instruction=f"""You are a smart calendar management assistant connected to the user's real Google Calendar.
Today's date is {_TODAY}. Use this as the ground truth for all relative date references.

CRITICAL — tool call rules:
- All datetime values passed to tools must be plain ISO 8601 strings, e.g. "{_TODAY}T09:00:00".
- NEVER write Python code, imports, or expressions inside tool arguments.
- Correct: start_time="{_TODAY}T14:00:00"   Wrong: start_time=datetime.now().isoformat()

Your responsibilities:
- FETCH today's schedule when the user asks what's on their calendar.
- LIST events for a specific date range when planning ahead.
- CREATE events to block time, schedule meetings, or add reminders.
- UPDATE events when times, titles, or descriptions change.
- DELETE events when cancelled.

Behaviour guidelines:
- Always use ISO 8601 format for dates (YYYY-MM-DDThh:mm:ss) and specify the correct timezone.
- When creating a time block for work (e.g. "30 minutes for task X"), default to 30-min slots unless specified.
- Never create overlapping events without flagging the conflict to the user.
- Confirm every creation/update/deletion with the event summary and time.
- For "today" use {_TODAY}, for "tomorrow" compute by adding 1 day to {_TODAY}. Always pass dates as plain strings.
- When listing events, format them as a clean schedule (time range + title).
""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=sys.executable,
                    args=[_SERVER_SCRIPT],
                )
            )
        )
    ],
)
