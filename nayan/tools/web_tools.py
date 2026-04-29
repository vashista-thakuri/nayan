"""Web search and news tools."""

from __future__ import annotations

from datetime import datetime

from langchain_core.tools import tool

from nayan.services import news_service, search_service


@tool
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web using SearchAPI.io.

    Args:
        query: Search query (e.g., "Python best practices").
        max_results: Max results to return (default 5).
    """
    results = search_service.web_search(query, max_results)
    if not results:
        return f"No results for '{query}'. SearchAPI may not be configured (set SEARCHAPI_API_KEY)."

    output = f"🔍 Web Search: '{query}' ({len(results)} results)\n\n"
    for item in results:
        pos = item.get("position", "?")
        title = item.get("title", "Untitled")
        url = item.get("link", "")
        snippet = item.get("snippet", "")
        output += f"{pos}. {title}\n   {snippet}\n   🔗 {url}\n\n"
    return output


@tool
def get_news(query: str, max_articles: int = 5) -> str:
    """Fetch recent news articles on a topic via NewsAPI.

    Args:
        query: Topic to search (e.g., "climate change", "Darjeeling tourism").
        max_articles: Max articles to return (default 5).
    """
    articles = news_service.search_news(query, max_articles)
    if not articles:
        return f"No news found for '{query}'. NewsAPI may not be configured (set NEWSAPI_KEY)."

    output = f"📰 News: '{query}' ({len(articles)} articles)\n\n"
    for idx, a in enumerate(articles, 1):
        title = a.get("title", "Untitled")
        source = a.get("source", {}).get("name", "Unknown")
        url = a.get("url", "")
        pub = a.get("publishedAt", "")
        desc = a.get("description", "")

        date_str = ""
        if pub:
            try:
                dt = datetime.fromisoformat(pub.replace("Z", "+00:00"))
                date_str = dt.strftime("%b %d, %Y")
            except Exception:
                date_str = pub

        output += f"{idx}. {title}\n   📅 {date_str} | 📰 {source}\n"
        if desc:
            output += f"   {desc[:150]}{'...' if len(desc) > 150 else ''}\n"
        output += f"   🔗 {url}\n\n"
    return output


TOOLS = [web_search, get_news]
