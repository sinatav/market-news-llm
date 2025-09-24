from typing import List, Dict, Any
from ..llm.client import LLMClient
from ..data.news_fetcher import NewsFetcher
from ..data.price_fetcher import PriceFetcher
from ..logger import logger
import json
import datetime
from typing import Optional


class NewsAnalyzer:
    """
    Uses an LLM to transform news articles + short price context into:
      - chain_of_thought: an explanation (string)
      - impacts: list of predicted impacts (asset class/ticker, direction, reason, confidence)
      - signals: optional trading suggestions (ticker, action, size, confidence)
    """

    SYSTEM_INSTRUCTION = (
        "You are a financial reasoning assistant that creates a short chain-of-thought mapping news events "
        "to market impacts. Provide two outputs: 1) a concise human-readable chain-of-thought explanation, "
        "and 2) a JSON block (must be valid JSON) with keys: 'impacts' (array) and 'signals' (array). "
        "Each impact: {asset: str, asset_type: 'commodity'|'stock'|'crypto'|'fx'|'other', "
        "direction: 'up'|'down'|'mixed'|'unknown', confidence: 0-1 float, reason: str}. "
        "Each signal: {ticker: str, action: 'buy'|'sell'|'hold', size: 'small'|'medium'|'large', confidence:0-1, rationale: str}. "
        "Be concise. Use the news text and price context provided, prefer conservative/confident language, and avoid hallucinating facts not implied by the news."
    )

    def __init__(self, llm: Optional[LLMClient] = None):
        self.llm = llm or LLMClient()
        self.news_fetcher = NewsFetcher()
        self.price_fetcher = PriceFetcher()

    def _build_prompt(self, news: Dict, price_summary: Dict) -> List[Dict]:
        """
        Returns chat messages list.
        news: {title, description, content, publishedAt, url}
        price_summary: dict from PriceFetcher.fetch_summary
        """
        title = news.get("title") or ""
        desc = news.get("description") or ""
        content = news.get("content") or ""
        published = news.get("publishedAt") or ""
        text = "\n".join(filter(None, [title, desc, content]))

        messages = [
            {"role": "system", "content": self.SYSTEM_INSTRUCTION},
            {"role": "user", "content": (
                f"Time: {datetime.datetime.utcnow().isoformat()} UTC\n"
                f"News (title + excerpt):\n\"\"\"\n{title}\n\n{desc}\n{content}\n\"\"\"\n\n"
                f"PublishedAt: {published}\n\n"
                f"Price summary for related tickers / commodities:\n{json.dumps(price_summary, indent=2)}\n\n"
                "Question: What are the likely immediate market impacts of this news (within 0-72 hours)? "
                "Explain briefly, then output a JSON block exactly matching the schema described in the system instruction. "
                "If you are uncertain about a predicted impact, set confidence low (e.g., 0.2-0.4)."
            )}
        ]
        return messages

    def analyze_single(self, news_item: Dict, related_tickers: List[str] = None) -> Dict[str, Any]:
        """
        Analyze a single news item.
        related_tickers: tickers to fetch price context for (optional)
        Returns a dict: {news, price_context, llm_text, parsed_json}
        """
        related_tickers = related_tickers or []
        price_context = {}
        for t in related_tickers:
            price_context[t] = self.price_fetcher.fetch_summary(t)

        messages = self._build_prompt(news_item, price_context)
        logger.info("Sending prompt to LLM for news: %s", (news_item.get("title") or "")[:120])
        resp = self.llm.chat(messages, model="deepseek-reasoner", max_tokens=800, temperature=0.0)
        text = resp.get("text", "")
        # try to parse last JSON block from the response
        parsed = None
        try:
            # find last '{' that begins a JSON object or array
            last_brace = text.rfind("{")
            if last_brace != -1:
                candidate = text[last_brace:]
                parsed = json.loads(candidate)
            else:
                # try to find between triple backticks
                if "```" in text:
                    parts = text.split("```")
                    for p in reversed(parts):
                        try:
                            parsed = json.loads(p.strip())
                            break
                        except Exception:
                            continue
        except Exception as e:
            logger.warning("Failed to parse JSON from LLM response: %s", e)
            parsed = None

        return {
            "news": news_item,
            "price_context": price_context,
            "llm_text": text,
            "parsed": parsed
        }

    def analyze_batch(self, news_items: List[Dict], default_related: List[str] = None) -> List[Dict]:
        results = []
        default_related = default_related or []
        for n in news_items:
            # identify candidate related tickers heuristically (ticker_query from fetcher) + default list
            related = []
            if n.get("ticker_query"):
                related.append(n.get("ticker_query"))
            related.extend(default_related)
            r = self.analyze_single(n, related_tickers=list(dict.fromkeys(related)))
            results.append(r)
        return results
