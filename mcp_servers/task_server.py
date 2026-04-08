"""
Task MCP Server — CRUD operations on SQLite tasks table.
Runs as a stdio MCP server consumed by TaskAgent and PlannerAgent.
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

DB_PATH = os.getenv("DB_PATH", "productivity.db")

# Lazy-initialised — SQLAlchemy takes ~2.4 s to import on this machine.
# Deferring until first tool call keeps server startup fast enough for the
# 5-second MCP list_tools handshake.
_db_resources = None


def _get_db_resources():
    """Lazily import SQLAlchemy + models and return (SessionLocal, Task)."""
    global _db_resources
    if _db_resources is None:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from database.models import Base, Task
        engine = create_engine(f"sqlite:///{DB_PATH}")
        Base.metadata.create_all(engine)
        _db_resources = (sessionmaker(bind=engine), Task)
    return _db_resources


mcp = FastMCP("task-manager")


@mcp.tool()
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
        The created task as a dict.
    """
    if priority not in ("low", "medium", "high"):
        return {"error": "priority must be 'low', 'medium', or 'high'"}

    SessionLocal, Task = _get_db_resources()
    with SessionLocal() as session:
        task = Task(
            title=title,
            description=description,
            status="todo",
            priority=priority,
            due_date=due_date,
        )
        session.add(task)
        session.commit()
        session.refresh(task)
        return {"success": True, "task": task.to_dict()}


@mcp.tool()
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
        A dict with a 'tasks' list.
    """
    SessionLocal, Task = _get_db_resources()
    with SessionLocal() as session:
        query = session.query(Task)
        if status:
            query = query.filter(Task.status == status)
        if priority:
            query = query.filter(Task.priority == priority)
        tasks = query.order_by(Task.created_at.desc()).all()
        return {"tasks": [t.to_dict() for t in tasks], "count": len(tasks)}


@mcp.tool()
def update_task(
    task_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    due_date: Optional[str] = None,
) -> dict:
    """
    Update one or more fields of an existing task.

    Args:
        task_id: The integer ID of the task to update.
        title: New title (optional).
        description: New description (optional).
        status: New status — 'todo', 'in_progress', or 'done' (optional).
        priority: New priority — 'low', 'medium', or 'high' (optional).
        due_date: New due date as ISO 8601 string (optional).

    Returns:
        The updated task as a dict.
    """
    SessionLocal, Task = _get_db_resources()
    with SessionLocal() as session:
        task = session.get(Task, task_id)
        if not task:
            return {"error": f"Task {task_id} not found"}

        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        if status is not None:
            if status not in ("todo", "in_progress", "done"):
                return {"error": "status must be 'todo', 'in_progress', or 'done'"}
            task.status = status
        if priority is not None:
            if priority not in ("low", "medium", "high"):
                return {"error": "priority must be 'low', 'medium', or 'high'"}
            task.priority = priority
        if due_date is not None:
            task.due_date = due_date

        task.updated_at = datetime.now(timezone.utc)
        session.commit()
        session.refresh(task)
        return {"success": True, "task": task.to_dict()}


@mcp.tool()
def complete_task(task_id: int) -> dict:
    """
    Mark a task as done.

    Args:
        task_id: The integer ID of the task to complete.

    Returns:
        The updated task as a dict.
    """
    SessionLocal, Task = _get_db_resources()
    with SessionLocal() as session:
        task = session.get(Task, task_id)
        if not task:
            return {"error": f"Task {task_id} not found"}
        task.status = "done"
        task.updated_at = datetime.now(timezone.utc)
        session.commit()
        session.refresh(task)
        return {"success": True, "task": task.to_dict()}


@mcp.tool()
def delete_task(task_id: int) -> dict:
    """
    Permanently delete a task.

    Args:
        task_id: The integer ID of the task to delete.

    Returns:
        A confirmation dict.
    """
    SessionLocal, Task = _get_db_resources()
    with SessionLocal() as session:
        task = session.get(Task, task_id)
        if not task:
            return {"error": f"Task {task_id} not found"}
        title = task.title
        session.delete(task)
        session.commit()
        return {"success": True, "deleted_task_id": task_id, "title": title}


if __name__ == "__main__":
    mcp.run(transport="stdio")
