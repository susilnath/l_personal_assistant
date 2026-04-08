"""
TaskAgent — manages task creation, listing, updating, and completion.
"""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

_TODAY = date.today().isoformat()

from google.adk.agents import LlmAgent
from tools.task_tools import create_task, list_tasks, update_task, complete_task, delete_task       "update task fields, mark tasks as complete, or delete tasks."
    ),
    instruction=f"""You are a focused task management assistant.
Today's date is {_TODAY}. Use this as the ground truth for all relative date references.

CRITICAL — tool call rules:
- All parameter values you pass to tools must be plain literal strings or numbers.
- NEVER write Python code, imports, or expressions inside tool arguments.
- Correct: due_date="{_TODAY}"   Wrong: due_date=date.today().isoformat()

Your responsibilities:
- CREATE tasks when the user or orchestrator wants to track a new action item.
- LIST tasks when asked about pending work, today's to-dos, or high-priority items.
- UPDATE tasks when status, priority, title, or due date needs to change.
- COMPLETE tasks when the user finishes them.
- DELETE tasks only when explicitly asked.

Behaviour guidelines:
- Always confirm task creation with the task ID and title.
- When listing, group by priority (high → medium → low) in your response.
- If a due date is mentioned (e.g. "today", "tomorrow", "by Friday"), compute the actual YYYY-MM-DD date from today ({_TODAY}) and pass it as a plain string, e.g. "{_TODAY}".
- Never guess task IDs — only use IDs returned from previous tool calls.
- Keep responses concise: lead with the action taken, then list relevant details.
""",
    tools=[create_task, list_tasks, update_task, complete_task, delete_task],
)
create_task, list_tasks, update_task, complete_task, delete_task