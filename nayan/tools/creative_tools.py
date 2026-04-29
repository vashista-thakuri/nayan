"""Creative & Media tools — taste tracking, media management, and content recommendations.

Your taste deserves intelligence, not algorithms.
Track movies, shows, books, music with personal ratings and cross-references.
"""

from __future__ import annotations

import statistics
import uuid
from datetime import datetime, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.memory.vector_store import search_memory, store_memory
from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── In-memory media stores ─────────────────────────────────────────────────

_media_library: list = []  # {id, title, type, rating, tags, notes, consumed_at, status}
_music_taste: list = []  # {artist, genre, mood, rating, discovered_via}
_content_queue: list = []  # {title, type, priority, reason, added_at}
_taste_profile: dict = {"genres": {}, "themes": {}, "decades": {}}


@tool
def log_media(
    title: str,
    media_type: str = "movie",
    rating: int = 0,
    tags: str = "",
    notes: str = "",
    status: str = "completed",
) -> str:
    """Log a movie, show, book, podcast, or game with personal rating and notes.

    Args:
        title: Title of the media (e.g., "Dune Part Two", "Shogun").
        media_type: Type — "movie", "show", "book", "podcast", "game", "anime", "documentary". Default "movie".
        rating: Personal rating 1-10 (0=unrated). Default 0.
        tags: Comma-separated tags (e.g., "sci-fi,epic,visuals").
        notes: Personal notes/review (e.g., "Best cinematography of 2024").
        status: "completed", "watching", "dropped", "want_to_watch". Default "completed".
    """
    item_id = str(uuid.uuid4())[:8]
    tag_list = [t.strip().lower() for t in tags.split(",") if t.strip()]

    entry = {
        "id": item_id,
        "title": title,
        "type": media_type,
        "rating": max(0, min(10, rating)),
        "tags": tag_list,
        "notes": notes,
        "status": status,
        "consumed_at": datetime.now(timezone.utc).isoformat(),
    }
    _media_library.append(entry)

    # Update taste profile
    for tag in tag_list:
        _taste_profile["genres"][tag] = _taste_profile["genres"].get(tag, 0) + 1

    # Store in memory for cross-referencing
    if rating > 0:
        try:
            store_memory(
                f"{'Loved' if rating >= 8 else 'Watched'} {media_type} '{title}'. Tags: {tags}. Notes: {notes}",
                metadata={"category": "media_taste", "type": media_type, "rating": str(rating)},
            )
        except Exception:
            pass

    rating_str = f"{'⭐' * (rating // 2)}" if rating else "unrated"
    output = f"🎬 Media logged [{item_id}]\n"
    output += f"   {title} ({media_type})\n"
    output += f"   Rating: {rating_str} ({rating}/10)\n"
    output += f"   Tags: {', '.join(tag_list) or 'none'}\n"
    output += f"   Status: {status}\n"
    if notes:
        output += f"   📝 {notes}\n"
    output += f"   Library: {len(_media_library)} total items"
    return output


@tool
def search_media_library(query: str, media_type: str = "", min_rating: int = 0) -> str:
    """Search your personal media library by title, tags, or notes.

    Args:
        query: Search term (searches title, tags, notes).
        media_type: Filter by type (optional). E.g., "movie", "book".
        min_rating: Minimum rating filter (0-10). Default 0 (all).
    """
    results = []
    query_lower = query.lower()

    for item in _media_library:
        if media_type and item["type"] != media_type:
            continue
        if min_rating and item["rating"] < min_rating:
            continue

        # Search across fields
        searchable = f"{item['title']} {' '.join(item['tags'])} {item['notes']}".lower()
        if query_lower in searchable:
            results.append(item)

    if not results:
        return f"No media found matching '{query}'{f' ({media_type})' if media_type else ''}."

    output = f"🎬 Media Library — {len(results)} results for '{query}':\n\n"
    for item in sorted(results, key=lambda x: -x["rating"]):
        stars = "⭐" * (item["rating"] // 2) if item["rating"] else "—"
        output += f"  [{item['id']}] {item['title']} ({item['type']})\n"
        output += f"    {stars} | {', '.join(item['tags'][:5])}\n"
        if item["notes"]:
            output += f"    📝 {item['notes'][:80]}\n"
        output += "\n"

    return output


@tool
def taste_analysis() -> str:
    """Analyze your media taste profile — genres, patterns, and preferences.

    Based on everything you've rated and logged.
    """
    if not _media_library:
        return "🎨 No media logged yet. Start with log_media!"

    # Aggregate stats
    by_type = {}
    by_rating = {}
    high_rated = []

    for item in _media_library:
        t = item["type"]
        by_type[t] = by_type.get(t, 0) + 1
        if item["rating"] > 0:
            if t not in by_rating:
                by_rating[t] = []
            by_rating[t].append(item["rating"])
        if item["rating"] >= 8:
            high_rated.append(item)

    total = len(_media_library)
    output = "🎨 Taste Profile Analysis\n"
    output += "━" * 40 + "\n"
    output += f"  Total library: {total} items\n\n"

    # Type breakdown
    output += "  By category:\n"
    for t, count in sorted(by_type.items(), key=lambda x: -x[1]):
        avg_r = statistics.mean(by_rating[t]) if t in by_rating and by_rating[t] else 0
        output += f"    {t:12s}: {count:3d} items (avg rating: {avg_r:.1f}/10)\n"

    # Top genres
    if _taste_profile["genres"]:
        output += "\n  Top genres/tags:\n"
        top_genres = sorted(_taste_profile["genres"].items(), key=lambda x: -x[1])[:8]
        for genre, count in top_genres:
            output += f"    {genre}: {count}\n"

    # Favorites
    if high_rated:
        output += "\n  ⭐ Your favorites (8+/10):\n"
        for item in high_rated[:5]:
            output += f"    • {item['title']} ({item['type']}) — {item['rating']}/10\n"

    return output


@tool
def get_recommendation(mood: str = "", media_type: str = "", based_on: str = "") -> str:
    """Get a personalized content recommendation based on taste and context.

    Cross-references your library and current mood for intelligent suggestions.

    Args:
        mood: Current mood (e.g., "tired", "inspired", "need escapism"). Optional.
        media_type: Preferred type (e.g., "movie", "book"). Optional.
        based_on: Title you loved — "I liked X, what else?" Optional.
    """
    suggestions = []

    if based_on:
        # Find the reference item
        ref = None
        for item in _media_library:
            if based_on.lower() in item["title"].lower():
                ref = item
                break

        if ref:
            # Find items with matching tags
            ref_tags = set(ref["tags"])
            for item in _media_library:
                if item["id"] == ref["id"]:
                    continue
                common = ref_tags & set(item["tags"])
                if common and item["rating"] >= 7:
                    suggestions.append(f"  • {item['title']} ({item['type']}) — shared: {', '.join(common)}")

            if not suggestions:
                suggestions.append(f"  No similar items in your library yet.")
                suggestions.append(f"  Based on '{ref['title']}' tags ({', '.join(ref['tags'])}),")
                suggestions.append(f"  try searching for similar works in those genres.")
        else:
            suggestions.append(f"  '{based_on}' not in your library. Log it first with log_media.")

    # Queue items
    queue_items = [q for q in _content_queue if not media_type or q["type"] == media_type]
    if queue_items:
        top = queue_items[:3]
        suggestions.append(f"\n  From your queue:")
        for q in top:
            suggestions.append(f"    📋 {q['title']} ({q['type']}) — {q['reason'][:50]}")

    if not suggestions:
        suggestions.append("  Add more rated media to get personalized recommendations!")
        suggestions.append("  The more you log, the better suggestions become.")

    output = f"💡 Content Recommendation\n"
    if mood:
        output += f"  Mood: {mood}\n"
    if media_type:
        output += f"  Type: {media_type}\n"
    output += "━" * 35 + "\n"
    output += "\n".join(suggestions)
    return output


@tool
def add_to_content_queue(
    title: str,
    media_type: str = "movie",
    priority: int = 3,
    reason: str = "",
) -> str:
    """Add content to your watch/read/play queue with priority.

    Args:
        title: Title to queue (e.g., "Three Body Problem").
        media_type: Type — "movie", "show", "book", "podcast", "game". Default "movie".
        priority: Priority 1-5 (1=watch next). Default 3.
        reason: Why it was recommended/added (e.g., "Friend rec", "Similar to Dune").
    """
    _content_queue.append({
        "title": title,
        "type": media_type,
        "priority": max(1, min(5, priority)),
        "reason": reason,
        "added_at": datetime.now(timezone.utc).isoformat(),
    })
    _content_queue.sort(key=lambda x: x["priority"])

    position = next(i for i, x in enumerate(_content_queue) if x["title"] == title) + 1
    output = f"📋 Added to queue: {title}\n"
    output += f"   Type: {media_type} | Priority: {'⭐' * (6 - priority)}\n"
    if reason:
        output += f"   Reason: {reason}\n"
    output += f"   Position: #{position} of {len(_content_queue)}"
    return output


@tool
def log_music_discovery(
    artist: str,
    track_or_album: str = "",
    genre: str = "",
    mood: str = "",
    rating: int = 0,
    discovered_via: str = "",
) -> str:
    """Log a music discovery for taste tracking.

    Args:
        artist: Artist name.
        track_or_album: Specific track or album name (optional).
        genre: Genre (e.g., "electronic", "indie-rock", "jazz"). Optional.
        mood: What mood this fits (e.g., "focus", "energetic", "melancholy"). Optional.
        rating: Rating 1-10. 0 = unrated.
        discovered_via: How you found it (e.g., "Spotify Discover", "friend"). Optional.
    """
    _music_taste.append({
        "artist": artist,
        "track_album": track_or_album,
        "genre": genre,
        "mood": mood,
        "rating": max(0, min(10, rating)),
        "discovered_via": discovered_via,
        "date": datetime.now(timezone.utc).isoformat(),
    })

    output = f"🎵 Music logged: {artist}"
    if track_or_album:
        output += f" — {track_or_album}"
    output += "\n"
    if genre:
        output += f"   Genre: {genre}\n"
    if mood:
        output += f"   Mood: {mood}\n"
    if rating:
        output += f"   Rating: {'🎵' * (rating // 2)} ({rating}/10)\n"
    output += f"   Library: {len(_music_taste)} tracks"
    return output


@tool
def content_queue_view(media_type: str = "", limit: int = 10) -> str:
    """View your content queue sorted by priority.

    Args:
        media_type: Filter by type (optional).
        limit: Max items to show (default 10).
    """
    items = _content_queue
    if media_type:
        items = [i for i in items if i["type"] == media_type]

    if not items:
        return "📋 Queue is empty! Add items with add_to_content_queue."

    output = f"📋 Content Queue ({len(items)} items)\n"
    output += "━" * 35 + "\n"
    for i, item in enumerate(items[:limit], 1):
        stars = "⭐" * (6 - item["priority"])
        output += f"  {i}. {item['title']} ({item['type']})\n"
        output += f"     {stars} | {item['reason'][:50]}\n"

    return output


TOOLS = [
    log_media,
    search_media_library,
    taste_analysis,
    get_recommendation,
    add_to_content_queue,
    content_queue_view,
    log_music_discovery,
]
