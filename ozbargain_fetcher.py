"""Fetch grocery deal posts from OzBargain's RSS feed as a Woolworths-coverage supplement."""
import feedparser

FEED_URL = "https://www.ozbargain.com.au/cat/groceries/feed"
WOOLIES_KEYWORDS = ("woolworths", "woolies", "wow")


def fetch_woolworths_posts(max_items=40):
    """Return recent OzBargain grocery posts that mention Woolworths."""
    feed = feedparser.parse(FEED_URL)
    posts = []
    for entry in feed.entries:
        haystack = f"{entry.get('title', '')} {entry.get('summary', '')}".lower()
        if not any(kw in haystack for kw in WOOLIES_KEYWORDS):
            continue
        posts.append({
            "title": entry.get("title"),
            "link": entry.get("link"),
            "summary": entry.get("summary", ""),
            "published": entry.get("published"),
        })
        if len(posts) >= max_items:
            break
    return posts


if __name__ == "__main__":
    posts = fetch_woolworths_posts()
    print(f"Found {len(posts)} Woolworths-related OzBargain posts")
    for p in posts[:10]:
        print(f"  {p['title']}  -> {p['link']}")
