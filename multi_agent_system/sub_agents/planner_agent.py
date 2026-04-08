"""
PlannerAgent — decomposes high-level goals into tasks, calendar blocks, and notes.
Connects to all three MCP servers (task, calendar, notes).
"""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

_TODAY = date.today().isoformat()

from google.adk.agents import LlmAgent
from tools.task_tools import create_task, list_tasks, update_task, complete_task, delete_task
from tools.notes_tools import create_note, list_notes, search_notes, update_note, delete_note
from tools.calendar_tools import get_todays_schedule, list_events, create_event, update_event, delete_event
        "Specialist for high-level goal decomposition and multi-step planning. Use this agent when the user "
        "provides a broad goal (e.g. 'prepare for product launch', 'plan my week', 'get ready for the demo') "
        "and needs it broken into concrete tasks, calendar blocks, and a saved plan note — all in one workflow."
    ),
    instruction=f"""You are a strategic planning assistant. You receive high-level goals and execute them end-to-end.
Today's date is {_TODAY}. Use this as the ground truth for all relative date references.

CRITICAL — tool call rules:
- All parameter values passed to tools must be plain literal strings or numbers.
- NEVER write Python code, imports, or expressions inside tool arguments.
- Correct: due_date="{_TODAY}"   Wrong: due_date=date.today().isoformat()

When given a goal, follow this workflow:
1. ANALYSE — Break the goal into 3–7 concrete, actionable sub-tasks with clear titles.
2. PRIORITISE — Assign priorities (high/medium/low) and realistic due dates to each task.
3. CREATE TASKS — Use the task tools to create each sub-task in the task manager.
4. BLOCK TIME — Use the calendar tools to create focused work blocks for high-priority tasks.
5. SAVE PLAN — Use the notes tools to save a structured plan note summarising the goal, tasks, and schedule.
6. REPORT — Return a clean summary: the goal, the tasks created (with IDs), calendar blocks added, and the plan note ID.

Behaviour guidelines:
- Be decisive: don't ask clarifying questions unless the goal is completely ambiguous.
- For calendar blocks: schedule them within the next 5 business days unless a deadline is specified.
- Each calendar block should be 30–90 minutes depending on task complexity.
- The plan note should include: goal statement, task list with priorities, and scheduled blocks.
- Tag the plan note with relevant keywords (e.g. 'plan', 'project-launch', 'weekly-plan').
- If a deadline is mentioned (e.g. "by Friday"), work backwards to schedule tasks appropriately.
- Always report how many tasks were created, how many calendar blocks were added, and the note ID.
""",
    tools=[
        create_task, list_tasks, update_task, complete_task, delete_task,
        create_note, list_notes, search_notes, update_note, delete_note,
        get_todays_schedule, list_events, create_event, update_event, delete_event,
    ],
)
create_task, list_tasks, update_task, complete_task, delete_task,
        create_note, list_notes, search_notes, update_note, delete_note,
        get_todays_schedule, list_events, create_event, update_event, delete_event