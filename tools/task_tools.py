"""
Task tools — Firestore-backed CRUD, registered directly with TaskAgent and PlannerAgent.
No MCP subprocess needed; ADK calls these as plain Python functions.

Task IDs are Firestore auto-generated string document IDs.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
TASKS_COLLECTION = "tasks"

_db = None


def _get_db():
    global _db
    if _db is None:
        from google.cloud import firestore
        _db = firestore.Client(project=GCP_PROJECT_ID)
    return _db


def create_task(
    title: str,
    description: Optional[str] = None,
    priority: str = "medium",
    due_date: Optional[str] = None,
) -> dict:
    """
    Create a new task.

    Args:
        title: Short title for the task (required).
        description: Optional detailed description.
        priority: One of 'low', 'medium', 'high'. Defaults to 'medium'.
        due_date: Optional due date as ISO 8601 string, e.g. '2026-04-10'.

    Returns:
        The created task as a dict with its assigned ID.
    """
    if priority not in ("low", "medium", "high"):
        return {"error": "priority must be 'low', 'medium', or 'high'"}

    now = datetime.now(timezone.utc).isoformat()
    doc_data = {
        "title": title,
        "description": description,
        "status": "todo",
        "priority": priority,
        "due_date": due_date,
        "created_at": now,
        "updated_at": now,
    }
    doc_ref = _get_db().collection(TASKS_COLLECTION).add(doc_data)
    doc_id = doc_ref[1].id
    return {"success": True, "task": {"id": doc_id, **doc_data}}


def list_tasks(
    status: Optional[str] = None,
    priority: Optional[str] = None,
) -> dict:
    """
    List tasks, optionally filtered by status and/or priority.

    Args:
        status: Filter by status — 'todo', 'in_progress', or 'done'. Omit for all.
        priority: Filter by priority — 'low', 'medium', or 'high'. Omit for all.

    Returns:
        A dict with a 'tasks' list and a 'count'.
    """
    from google.cloud import firestore as _fs
    col = _get_db().collection(TASKS_COLLECTION)
    query = col.order_by("created_at", direction=_fs.Query.DESCENDING)
    if status:
        query = col.where("status", "==", status)
    if priority:
        query = query.where("priority", "==", priority)
    docs = query.stream()
    tasks = [{"id": doc.id, **doc.to_dict()} for doc in docs]
    return {"tasks": tasks, "count": len(tasks)}


def update_task(
    task_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    due_date: Optional[str] = None,
) -> dict:
    """
    Update one or more fields of an existing task.

    Args:
        task_id: The Firestore document ID of the task to update.
        title: New title (optional).
        description: New description (optional).
        status: New status — 'todo', 'in_progress', or 'done' (optional).
        priority: New priority — 'low', 'medium', or 'high' (optional).
        due_date: New due date as ISO 8601 string (optional).

    Returns:
        The updated task as a dict.
    """
    doc_ref = _get_db().collection(TASKS_COLLECTION).document(task_id)
    doc = doc_ref.get()
    if not doc.exists:
        return {"error": f"Task '{task_id}' not found"}

    if status is not None and status not in ("todo", "in_progress", "done"):
        return {"error": "status must be 'todo', 'in_progress', or 'done'"}
    if priority is not None and priority not in ("low", "medium", "high"):
        return {"error": "priority must be 'low', 'medium', or 'high'"}

    updates = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if title is not None:
        updates["title"] = title
    if description is not None:
        updates["description"] = description
    if status is not None:
        updates["status"] = status
    if priority is not None:
        updates["priority"] = priority
    if due_date is not None:
        updates["due_date"] = due_date

    doc_ref.update(updates)
    updated = doc_ref.get().to_dict()
    return {"success": True, "task": {"id": task_id, **updated}}


def complete_task(task_id: str) -> dict:
    """
    Mark a task as done.

    Args:
        task_id: The Firestore document ID of the task to complete.

    Returns:
        The updated task as a dict.
    """
    doc_ref = _get_db().collection(TASKS_COLLECTION).document(task_id)
    doc = doc_ref.get()
    if not doc.exists:
        return {"error": f"Task '{task_id}' not found"}

    updates = {
        "status": "done",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    doc_ref.update(updates)
    updated = doc_ref.get().to_dict()
    return {"success": True, "task": {"id": task_id, **updated}}


def delete_task(task_id: str) -> dict:
    """
    Permanently delete a task.

    Args:
        task_id: The Firestore document ID of the task to delete.

    Returns:
        A confirmation dict.
    """
    doc_ref = _get_db().collection(TASKS_COLLECTION).document(task_id)
    doc = doc_ref.get()
    if not doc.exists:
        return {"error": f"Task '{task_id}' not found"}
    title = doc.to_dict().get("title", "")
    doc_ref.delete()
    return {"success": True, "deleted_task_id": task_id, "title": title}
