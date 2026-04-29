"""Notes tools — personal second brain backed by SQLite.

Provides quick note-taking with tags and full-text search.
"""

from __future__ import annotations

from datetime import datetime, timezone

from langchain_core.tools import tool

from nayan.db.models import get_session
from nayan.observability.logging import get_logger

log = get_logger(__name__)


# We'll use the existing DB infrastructure with a simple notes table
# The Note model is registered via db/models.py


@tool
def create_note(title: str, content: str, tags: str = "") -> str:
    """Create a new note in your personal knowledge base.

    Args:
        title: Short descriptive title for the note.
        content: Full text content of the note.
        tags: Comma-separated tags (e.g., "python,learning,project-x").
    """
    from nayan.db.models import Note

    db = get_session()
    try:
        note = Note(
            title=title.strip(),
            content=content.strip(),
            tags=tags.strip().lower(),
        )
        db.add(note)
        db.commit()
        log.info("note_created", title=title)
        return f"✅ Note created: \"{title}\"\n   Tags: {tags or 'none'}"
    except Exception as e:
        db.rollback()
        return f"❌ Failed to create note: {e}"
    finally:
        db.close()


@tool
def search_notes(query: str, max_results: int = 10) -> str:
    """Search notes by title, content, or tags.

    Args:
        query: Search term (searches title, content, and tags).
        max_results: Maximum results to return (default 10).
    """
    from nayan.db.models import Note

    db = get_session()
    try:
        results = (
            db.query(Note)
            .filter(
                Note.title.ilike(f"%{query}%")
                | Note.content.ilike(f"%{query}%")
                | Note.tags.ilike(f"%{query}%")
            )
            .order_by(Note.created_at.desc())
            .limit(max_results)
            .all()
        )

        if not results:
            return f"No notes matching '{query}'."

        lines = [f"📝 Found {len(results)} note(s):"]
        for note in results:
            date = note.created_at.strftime("%b %d") if note.created_at else ""
            tags = f" [{note.tags}]" if note.tags else ""
            preview = note.content[:80].replace("\n", " ")
            lines.append(f"  • **{note.title}**{tags} ({date})")
            lines.append(f"    {preview}...")

        return "\n".join(lines)
    finally:
        db.close()


@tool
def list_notes(limit: int = 20) -> str:
    """List recent notes.

    Args:
        limit: Maximum notes to show (default 20).
    """
    from nayan.db.models import Note

    db = get_session()
    try:
        notes = db.query(Note).order_by(Note.created_at.desc()).limit(limit).all()
        if not notes:
            return "No notes yet. Create one with create_note."

        lines = [f"📝 Recent Notes ({len(notes)}):"]
        for note in notes:
            date = note.created_at.strftime("%b %d, %H:%M") if note.created_at else ""
            tags = f" [{note.tags}]" if note.tags else ""
            lines.append(f"  • {note.title}{tags} — {date}")

        return "\n".join(lines)
    finally:
        db.close()


@tool
def delete_note(title: str) -> str:
    """Delete a note by title.

    Args:
        title: Exact title of the note to delete.
    """
    from nayan.db.models import Note

    db = get_session()
    try:
        note = db.query(Note).filter(Note.title == title.strip()).first()
        if not note:
            return f"❌ Note '{title}' not found. Use list_notes or search_notes to find it."
        db.delete(note)
        db.commit()
        return f"✅ Deleted note: \"{title}\""
    except Exception as e:
        db.rollback()
        return f"❌ Failed to delete: {e}"
    finally:
        db.close()


TOOLS = [create_note, search_notes, list_notes, delete_note]
