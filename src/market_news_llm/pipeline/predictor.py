from typing import List, Dict, Any
from ..analyzer.news_analyzer import NewsAnalyzer
from ..data.news_fetcher import NewsFetcher
from ..data.price_fetcher import PriceFetcher
from ..config import settings
from ..logger import logger

class SignalPipeline:
    def __init__(self, analyzer: NewsAnalyzer = None):
        self.analyzer = analyzer or NewsAnalyzer()
        self.news_fetcher = NewsFetcher()
        self.price_fetcher = PriceFetcher()

    def analyze_tickers(self, tickers: List[str] = None, per_ticker: int = 3) -> List[Dict[str, Any]]:
        tickers = tickers or settings.DEFAULT_TICKERS
        logger.info("Analyzing tickers: %s", tickers)
        # fetch news for these tickers
        news_items = self.news_fetcher.fetch_for_tickers(tickers, max_per_ticker=per_ticker)
        results = self.analyzer.analyze_batch(news_items, default_related=tickers)
        # flatten parsed signals into a simple view
        outputs = []
        for r in results:
            parsed = r.get("parsed") or {}
            impacts = parsed.get("impacts") if isinstance(parsed, dict) else None
            signals = parsed.get("signals") if isinstance(parsed, dict) else None
            outputs.append({
                "news": r.get("news"),
                "llm_text": r.get("llm_text"),
                "impacts": impacts,
                "signals": signals
            })
        return outputs
