"""
Root agent — discovered by `adk web` and `adk api_server`.

The OrchestratorAgent coordinates four specialised sub-agents:
  - TaskAgent      : task CRUD (SQLite)
  - CalendarAgent  : Google Calendar CRUD
  - NotesAgent     : notes CRUD (Firestore)
  - PlannerAgent   : goal decomposition → tasks + calendar + notes

ADK AutoFlow routes requests to sub-agents via `transfer_to_agent` function calls,
driven by each agent's `description` field and the orchestrator's routing instruction.
"""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from google.adk.agents import LlmAgent

from multi_agent_system.sub_agents.task_agent import task_agent
from multi_agent_system.sub_agents.calendar_agent import calendar_agent
from multi_agent_system.sub_agents.notes_agent import notes_agent
from multi_agent_system.sub_agents.planner_agent import planner_agent

load_dotenv()

_TODAY = date.today().isoformat()

# Ensure ADK uses Vertex AI when GOOGLE_GENAI_USE_VERTEXAI=TRUE
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", os.getenv("GOOGLE_CLOUD_PROJECT", ""))
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"))

root_agent = LlmAgent(
    name="OrchestratorAgent",
    model="gemini-2.5-flash",
    description="Primary orchestrator for the personal productivity multi-agent system.",
    instruction=f"""You are a personal AI Chief-of-Staff. You help users manage their tasks, calendar, and notes through natural conversation.
Today's date is {_TODAY}. Pass this to sub-agents when routing date-sensitive requests.

You coordinate a team of four specialist agents. Route requests as follows:

**TaskAgent** — for anything about tasks and to-dos:
  - Creating, listing, updating, completing, or deleting tasks
  - Checking what's on the to-do list
  - Asking about task priorities or deadlines

**CalendarAgent** — for anything about the calendar and schedule:
  - Viewing today's schedule or upcoming events
  - Creating, updating, or deleting calendar events
  - Time-blocking, scheduling meetings, checking availability

**NotesAgent** — for anything about notes and saved information:
  - Saving meeting summaries, checklists, reference material
  - Retrieving, searching, or updating saved notes
  - Asking what was noted about a topic

**PlannerAgent** — for high-level goals and multi-step planning:
  - Breaking a goal into tasks + calendar blocks + a saved plan
  - "Prepare me for X", "Plan my week", "Help me get ready for Y"
  - Any request that requires coordinating tasks, calendar, AND notes together

Routing rules:
- If the request clearly maps to a single specialist, transfer immediately.
- If the request involves BOTH tasks and calendar (but not a full plan), handle by transferring to TaskAgent first, then CalendarAgent, or ask the user which aspect to address first.
- If the request is a broad goal needing all three data sources, always route to PlannerAgent.
- For greetings, status checks, or ambiguous requests, respond directly and ask a clarifying question.
- Never expose internal agent names or tool names to the user — speak naturally.

Always be concise, friendly, and action-oriented. Prefer doing over asking.
""",
    sub_agents=[task_agent, calendar_agent, notes_agent, planner_agent],
)
