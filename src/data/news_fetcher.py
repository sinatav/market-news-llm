import requests
from typing import List, Dict
from ..config import settings
from ..logger import logger
from ..utils.text_cleaner import clean_text
import time
import xml.etree.ElementTree as ET
from typing import Optional

class NewsFetcher:
    """
    Fetches news articles for queries. Prefer NEWSAPI (key needed), otherwise uses Google News RSS search.
    Each item returned is a dict with keys: title, description, content, publishedAt, source, url
    """

    NEWSAPI_URL = "https://newsapi.org/v2/everything"
    GOOGLE_NEWS_RSS = "https://news.google.com/rss/search?q={query}"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.NEWSAPI_KEY

    def fetch(self, query: str, page_size: int = 20) -> List[Dict]:
        if self.api_key:
            try:
                params = {
                    "q": query,
                    "pageSize": page_size,
                    "language": "en",
                    "sortBy": "publishedAt",
                    "apiKey": self.api_key
                }
                r = requests.get(self.NEWSAPI_URL, params=params, timeout=15)
                if r.status_code == 200:
                    items = []
                    data = r.json()
                    for art in data.get("articles", []):
                        items.append({
                            "title": art.get("title"),
                            "description": art.get("description"),
                            "content": art.get("content"),
                            "publishedAt": art.get("publishedAt"),
                            "source": art.get("source", {}).get("name"),
                            "url": art.get("url")
                        })
                    return items
                else:
                    logger.warning("NewsAPI returned %s; falling back to RSS", r.status_code)
            except Exception as e:
                logger.exception("NewsAPI error: %s; falling back to RSS", e)

        # fallback: simple Google News RSS parse
        q_enc = requests.utils.requote_uri(query)
        rss_url = self.GOOGLE_NEWS_RSS.format(query=q_enc)
        try:
            r = requests.get(rss_url, timeout=10)
            r.raise_for_status()
            root = ET.fromstring(r.content)
            items = []
            for item in root.findall(".//item")[:page_size]:
                title = item.findtext("title")
                desc = item.findtext("description")
                link = item.findtext("link")
                pub = item.findtext("pubDate")
                items.append({
                    "title": title,
                    "description": desc,
                    "content": desc,
                    "publishedAt": pub,
                    "source": None,
                    "url": link
                })
            return items
        except Exception as e:
            logger.exception("RSS news fetch failed for %s: %s", query, e)
            return []

    def fetch_for_tickers(self, tickers: List[str], max_per_ticker: int = 10) -> List[Dict]:
        results = []
        for t in tickers:
            q = f"{t} OR {t.split('/')[0]} OR {t.replace('/', ' ')}"
            arts = self.fetch(q, page_size=max_per_ticker)
            for a in arts:
                a["ticker_query"] = t
                # clean texts
                a["title_clean"] = clean_text(a.get("title", ""))
                a["description_clean"] = clean_text(a.get("description", ""))
            results.extend(arts)
            time.sleep(0.2)
        return results
