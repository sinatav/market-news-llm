import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # LLM keys
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://openrouter.ai/api/v1").strip()
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()

    # News
    NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", "").strip()

    # Market tickers; allow mixing stock tickers e.g. (AAPL) and crypto (BTC/USDT)
    tickers = "AAPL,MSFT,BTC/USDT"
    DEFAULT_TICKERS = [t.strip() for t in os.getenv("DEFAULT_TICKERS", tickers).split(",")]

    # Price fetcher
    # kraken been working better than binance
    CRYPTO_EXCHANGE = os.getenv("CRYPTO_EXCHANGE", "kraken")
    YFINANCE_TZ = os.getenv("YFINANCE_TZ", "UTC")

    # Misc
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    MODEL_PATH = os.getenv("MODEL_PATH", "./models/placeholder.joblib")

settings = Settings()
