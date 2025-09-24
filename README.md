# Market News LLM Signals

LLM-first pipeline to transform news into structured market impact reasoning and trading signals.

## Features
- LLM-based chain-of-thought mapping: news → impacts → signals (use DeepSeek or OpenRouter)
- News fetching (NewsAPI or Google News RSS fallback)
- Price context: yfinance (stocks) + ccxt (crypto)
- FastAPI server with `/analyze` and `/signals` endpoints
- Modular and OOP design; easy to extend

## Quickstart
1. Copy `.env.example` → `.env` and provide `DEEPSEEK_API_KEY` or `OPENROUTER_API_KEY`. Optionally set `NEWSAPI_KEY`.
2. Install deps:
```bash
pip install -r requirements
```
3. Run server:
```bash
uvicorn src.market_news_llm.api.server:app-reload
```
4. Example:
- `POST /analyze` with JSON `{"tickers":["AAPL","BTC/USDT"], "per_ticker": 3}` returns LLM analyses.

## Notes on LLM usage
- Prefer DeepSeek models: `deepseek-reasoner` for higher-reasoning outputs (prompt asks for JSON + chain-of-thought).
- If you do not have a DeepSeek key, OpenRouter (if enabled) can expose free DeepSeek R1 provider for experimental use.
- Keep model temperature low (0.0 - 0.3) for deterministic reasoning.
- Always sanity-check LLM outputs — they can hallucinate. Use confidence values and calibrate with backtests.

## Next steps I want to work on...
- Add an automated backtester that measures realized returns after LLM signals.
- Add a calibration ML model that maps LLM confidence → trade size.
- Add persistent caching, rate-limits, authentication, and a job worker (e.g., Celery) for scheduled runs.