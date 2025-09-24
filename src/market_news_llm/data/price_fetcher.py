import yfinance as yf
import ccxt
import numpy as np
from datetime import datetime
from typing import Dict
from ..config import settings
from ..logger import logger

class PriceFetcher:
    def __init__(self, crypto_exchange: str = None):
        self.crypto_exchange = crypto_exchange or settings.CRYPTO_EXCHANGE
        try:
            self.ccxt_exchange = getattr(ccxt, self.crypto_exchange)()
        except Exception as e:
            logger.warning("ccxt exchange init failed (%s): %s", self.crypto_exchange, e)
            self.ccxt_exchange = None

    def is_crypto(self, ticker: str) -> bool:
        # simple heuristic: contains slash like BTC/USDT or endswith -USD for Yahoo (BTC-USD)
        return "/" in ticker or "-" in ticker and any(sym in ticker.upper() for sym in ["BTC","ETH","USDT","USD"])

    def fetch_summary(self, ticker: str) -> Dict:
        """
        Returns a dict with last_price, pct_1h, pct_24h, vol_24h, symbol
        For stocks (AAPL) uses yfinance; for crypto (BTC/USDT) uses ccxt if available, else yfinance ticker like BTC-USD.
        """
        logger.debug("Fetching price summary for %s", ticker)
        try:
            if "/" in ticker and self.ccxt_exchange:
                # crypto via ccxt
                symbol = ticker
                ticker_id = symbol
                ticker_data = self.ccxt_exchange.fetch_ticker(ticker_id)
                last = float(ticker_data.get("last", np.nan) or np.nan)
                pct_24h = float(ticker_data.get("percentage", 0.0) or 0.0)
                vol_24h = float(ticker_data.get("quoteVolume", 0.0) or 0.0)
                # 1h change not always available -> compute naive
                # Try OHLCV: fetch_ohlcv for 1h and 24h if available
                pct_1h = 0.0
                try:
                    ohlcv = self.ccxt_exchange.fetch_ohlcv(symbol, timeframe='1h', limit=2)
                    if len(ohlcv) >= 2:
                        prev = ohlcv[-2][4]
                        pct_1h = (last / prev - 1) * 100 if prev else 0.0
                except Exception:
                    pct_1h = 0.0
                return {
                    "symbol": symbol,
                    "last_price": last,
                    "pct_1h": float(pct_1h),
                    "pct_24h": float(pct_24h),
                    "vol_24h": float(vol_24h),
                    "source": "ccxt"
                }

            # fallback / stocks via yfinance
            yf_symbol = ticker.replace("/", "-")  # BTC/USDT -> BTC-USDT sometimes
            tk = yf.Ticker(yf_symbol)
            # get recent history 2 days intraday if possible
            now = datetime.utcnow()
            hist = tk.history(period="2d", interval="1h", actions=False, prepost=False)
            if hist.empty:
                # try daily
                hist = tk.history(period="7d", interval="1d", actions=False, prepost=False)
            if not hist.empty:
                last = float(hist["Close"].iloc[-1])
                # compute pct changes
                pct_24h = float((hist["Close"].iloc[-1] / hist["Close"].iloc[0] - 1) * 100) if len(hist) >=2 else 0.0
                pct_1h = 0.0
                if len(hist) >=2:
                    prev = hist["Close"].iloc[-2]
                    pct_1h = float((hist["Close"].iloc[-1] / prev - 1) * 100)
                vol_24h = float(hist["Volume"].tail(24).mean()) if "Volume" in hist.columns else 0.0
            else:
                last = float("nan"); pct_1h = 0.0; pct_24h = 0.0; vol_24h = 0.0

            return {
                "symbol": ticker,
                "last_price": last,
                "pct_1h": pct_1h,
                "pct_24h": pct_24h,
                "vol_24h": vol_24h,
                "source": "yfinance"
            }
        except Exception as e:
            logger.exception("Price fetch failed for %s: %s", ticker, e)
            return {
                "symbol": ticker,
                "last_price": None,
                "pct_1h": 0.0,
                "pct_24h": 0.0,
                "vol_24h": 0.0,
                "source": "error"
            }
