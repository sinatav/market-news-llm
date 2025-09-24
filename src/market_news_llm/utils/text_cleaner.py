import re
from typing import List

def clean_text(text: str) -> str:
    if text is None:
        return ""
    t = text.lower()
    t = re.sub(r"http\S+|www\.\S+", " ", t)
    t = re.sub(r"[^a-z0-9\s\.\,\-\/]", " ", t)  # keeping slashes for crypto tickers like BTC/USDT
    t = re.sub(r"\s+", " ", t).strip()
    return t

def batch_clean(texts: List[str]) -> List[str]:
    return [clean_text(t) for t in texts]
