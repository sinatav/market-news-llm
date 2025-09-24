from fastapi import FastAPI, Query
from typing import List, Optional
from ..pipeline.predictor import SignalPipeline
from pydantic import BaseModel

app = FastAPI(title="Market News LLM Signals", version="0.1")
pipeline = SignalPipeline()

class AnalyzeRequest(BaseModel):
    tickers: Optional[List[str]] = None
    per_ticker: Optional[int] = 3

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    tickers = req.tickers or None
    results = pipeline.analyze_tickers(tickers, per_ticker=req.per_ticker)
    return {"count": len(results), "results": results}

@app.get("/signals")
def signals(tickers: Optional[str] = Query(None, description="comma separated tickers"), per_ticker: int = 2):
    t_list = [t.strip() for t in tickers.split(",")] if tickers else None
    res = pipeline.analyze_tickers(t_list, per_ticker=per_ticker)
    return {"count": len(res), "results": res}
