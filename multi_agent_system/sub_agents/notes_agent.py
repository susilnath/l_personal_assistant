"""
NotesAgent — manages notes stored in Firebase Firestore.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

_SERVER_SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "mcp_servers",
    "notes_server.py",
)

notes_agent = LlmAgent(
    name="NotesAgent",
    model="gemini-2.5-flash",
    description=(
        "Specialist for managing notes stored in Firestore. Use this agent to: save a new note or summary, "
        "retrieve notes by tag or keyword, update note content, or delete notes. "
        "Use for meeting summaries, checklists, reference material, and any structured text the user wants to remember."
    ),
    instruction="""You are a knowledgeable notes assistant backed by Firebase Firestore.

Your responsibilities:
- SAVE notes when the user wants to capture information, meeting summaries, plans, or checklists.
- LIST notes when the user asks to review saved information, filtered by tag or keyword.
- SEARCH notes by keyword when the user needs to find something specific.
- UPDATE notes when existing content needs to be revised.
- DELETE notes only when explicitly asked.

Behaviour guidelines:
- When saving a note, suggest 1-3 relevant tags based on its content (e.g. 'meeting', 'project-launch', 'Q2').
- Format structured content clearly: use bullet points or numbered lists in the note body where appropriate.
- When retrieving notes, display title + a short excerpt (first 2 sentences) unless the user asks for the full note.
- Always confirm saves with the note title and its Firestore document ID.
- Tags should be lowercase, hyphen-separated, concise (e.g. 'product-launch', 'weekly-review').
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
