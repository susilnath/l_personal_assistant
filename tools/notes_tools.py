"""
Notes tools — Firestore-backed CRUD, registered directly with NotesAgent and PlannerAgent.
No MCP subprocess needed; ADK calls these as plain Python functions.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
NOTES_COLLECTION = "notes"

_db = None


def _get_db():
    global _db
    if _db is None:
        from google.cloud import firestore
        _db = firestore.Client(project=GCP_PROJECT_ID)
    return _db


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
    from google.cloud import firestore as _fs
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


def list_notes(tag: Optional[str] = None, limit: int = 20) -> dict:
    """
    List notes from Firestore, optionally filtered by a single tag.

    Args:
        tag: Filter notes that contain this tag. Omit to list all.
        limit: Maximum number of notes to return (default 20).

    Returns:
        A dict with a 'notes' list.
    """
    from google.cloud import firestore as _fs
    col = _get_db().collection(NOTES_COLLECTION)
    if tag:
        query = col.where("tags", "array_contains", tag).limit(limit)
    else:
        query = col.order_by("created_at", direction=_fs.Query.DESCENDING).limit(limit)
    docs = query.stream()
    notes = [{"id": doc.id, **doc.to_dict()} for doc in docs]
    return {"notes": notes, "count": len(notes)}


def search_notes(keyword: str, limit: int = 10) -> dict:
    """
    Search notes whose title or content contains the keyword (case-insensitive).

    Args:
        keyword: Word or phrase to search for.
        limit: Maximum number of results to return (default 10).

    Returns:
        A dict with a 'notes' list of matching notes.
    """
    from google.cloud import firestore as _fs
    col = _get_db().collection(NOTES_COLLECTION)
    all_docs = col.order_by("created_at", direction=_fs.Query.DESCENDING).stream()
    keyword_lower = keyword.lower()
    matches = []
    for doc in all_docs:
        data = doc.to_dict()
        if keyword_lower in data.get("title", "").lower() or keyword_lower in data.get("content", "").lower():
            matches.append({"id": doc.id, **data})
        if len(matches) >= limit:
            break
    return {"notes": matches, "count": len(matches)}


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
    updates = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if title is not None:
        updates["title"] = title
    if content is not None:
        updates["content"] = content
    if tags is not None:
        updates["tags"] = [t.strip() for t in tags.split(",")]
    doc_ref.update(updates)
    updated = doc_ref.get().to_dict()
    return {"success": True, "note": {"id": note_id, **updated}}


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
