from src.market_news_llm.utils.text_cleaner import clean_text

def test_clean_basic():
    s = "Iran attacked Israel — oil prices up. See https://news.example.com"
    out = clean_text(s)
    assert "iran" in out and "attacked" in out and "oil" in out
    assert "http" not in out

test_clean_basic()
