"""
Notes MCP Server — CRUD operations on Firestore 'notes' collection.
Runs as a stdio MCP server consumed by NotesAgent and PlannerAgent.

Auth: Uses Application Default Credentials (ADC) — the same credentials
used for Vertex AI. Run `gcloud auth application-default login` once,
or set GOOGLE_APPLICATION_CREDENTIALS to a service account JSON path.
No separate Firebase project needed — Firestore runs in your GCP project.
"""

import os
import sys
import logging

# Redirect ALL output to stderr — stdout is reserved for the MCP stdio protocol.
logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
NOTES_COLLECTION = "notes"

# Lazy-initialised — do NOT import or connect at module load time.
# google.cloud.firestore takes ~3 s to import (gRPC libs) which would push
# the server past the 5-second MCP list_tools handshake timeout.
_db = None


def _get_db():
    global _db
    if _db is None:
        from google.cloud import firestore  # deferred heavy import
        _db = firestore.Client(project=GCP_PROJECT_ID)
    return _db


mcp = FastMCP("notes-manager")


@mcp.tool()
def create_note(
    title: str,
    content: str,
    tags: Optional[str] = None,
) -> dict:
    """
    Create a new note in Firestore.

    Args:
        title: Title of the note (required).
        content: Full text body of the note (required).
        tags: Comma-separated tag string, e.g. 'work,meeting,Q2'. Optional.

    Returns:
        The created note including its Firestore document ID.
    """
    now = datetime.now(timezone.utc).isoformat()
    tag_list = [t.strip() for t in tags.split(",")] if tags else []

    doc_data = {
        "title": title,
        "content": content,
        "tags": tag_list,
        "created_at": now,
        "updated_at": now,
    }
    doc_ref = _get_db().collection(NOTES_COLLECTION).add(doc_data)
    doc_id = doc_ref[1].id
    return {"success": True, "note": {"id": doc_id, **doc_data}}


@mcp.tool()
def list_notes(tag: Optional[str] = None, limit: int = 20) -> dict:
    """
    List notes from Firestore, optionally filtered by a single tag.

    Args:
        tag: Filter notes that contain this tag. Omit to list all.
        limit: Maximum number of notes to return (default 20).

    Returns:
        A dict with a 'notes' list.
    """
    col = _get_db().collection(NOTES_COLLECTION)
    if tag:
        query = col.where("tags", "array_contains", tag).limit(limit)
    else:
        query = col.order_by("created_at", direction=firestore.Query.DESCENDING).limit(limit)

    docs = query.stream()
    notes = [{"id": doc.id, **doc.to_dict()} for doc in docs]
    return {"notes": notes, "count": len(notes)}


@mcp.tool()
def search_notes(keyword: str, limit: int = 10) -> dict:
    """
    Search notes whose title contains the keyword (case-insensitive, client-side filter).

    Args:
        keyword: Word or phrase to search for in note titles.
        limit: Maximum number of results to return (default 10).

    Returns:
        A dict with a 'notes' list of matching notes.
    """
    col = _get_db().collection(NOTES_COLLECTION)
    all_docs = col.order_by("created_at", direction=firestore.Query.DESCENDING).stream()
    keyword_lower = keyword.lower()
    matches = []
    for doc in all_docs:
        data = doc.to_dict()
        if keyword_lower in data.get("title", "").lower() or keyword_lower in data.get("content", "").lower():
            matches.append({"id": doc.id, **data})
        if len(matches) >= limit:
            break
    return {"notes": matches, "count": len(matches)}


@mcp.tool()
def update_note(
    note_id: str,
    title: Optional[str] = None,
    content: Optional[str] = None,
    tags: Optional[str] = None,
) -> dict:
    """
    Update fields of an existing note.

    Args:
        note_id: The Firestore document ID of the note.
        title: New title (optional).
        content: New body content (optional).
        tags: New comma-separated tag string (optional). Replaces existing tags.

    Returns:
        The updated note as a dict.
    """
    doc_ref = _get_db().collection(NOTES_COLLECTION).document(note_id)
    doc = doc_ref.get()
    if not doc.exists:
        return {"error": f"Note '{note_id}' not found"}

    updates: dict = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if title is not None:
        updates["title"] = title
    if content is not None:
        updates["content"] = content
    if tags is not None:
        updates["tags"] = [t.strip() for t in tags.split(",")]

    doc_ref.update(updates)
    updated = doc_ref.get().to_dict()
    return {"success": True, "note": {"id": note_id, **updated}}


@mcp.tool()
def delete_note(note_id: str) -> dict:
    """
    Permanently delete a note from Firestore.

    Args:
        note_id: The Firestore document ID of the note to delete.

    Returns:
        A confirmation dict.
    """
    doc_ref = _get_db().collection(NOTES_COLLECTION).document(note_id)
    doc = doc_ref.get()
    if not doc.exists:
        return {"error": f"Note '{note_id}' not found"}
    title = doc.to_dict().get("title", "")
    doc_ref.delete()
    return {"success": True, "deleted_note_id": note_id, "title": title}


if __name__ == "__main__":
    mcp.run(transport="stdio")
