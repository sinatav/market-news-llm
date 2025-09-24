from src.market_news_llm.analyzer.news_analyzer import NewsAnalyzer

def test_build_prompt_shape():
    na = NewsAnalyzer()
    fake_news = {"title":"Country A attacked Country B", "description":"Short desc", "content":"Long content", "publishedAt":"2025-09-24"}
    # build prompt messages but don't call LLM
    messages = na._build_prompt(fake_news, {"AAPL": {"last_price": 180}})
    assert isinstance(messages, list)
    assert any("News (title" in m.get("content","") or "News (title" in str(m.get("content","")) for m in messages)

test_build_prompt_shape()
