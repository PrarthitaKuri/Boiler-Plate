import json
import requests
from typing import ClassVar, Dict, List
from crewai.tools import BaseTool
from core.config import settings


class MarketVolatilityTool(BaseTool):
    name: str = "MarketVolatilityTool"
    description: str = (
        "Retrieves current market volatility metrics including sector ETF performance "
        "and index data. Use this to quantify how turbulent the current market is."
    )

    def _run(self, sector: str = "technology") -> str:
        api_key = settings.ALPHA_VANTAGE_API_KEY
        if not api_key:
            return json.dumps(self._mock_market_data(sector))

        sector_etf_map = {
            "technology": "XLK", "healthcare": "XLV", "finance": "XLF",
            "energy": "XLE", "consumer": "XLY", "industrials": "XLI", "utilities": "XLU",
        }
        etf_symbol = sector_etf_map.get(sector.lower(), "SPY")
        results = {}

        try:
            resp = requests.get(
                "https://www.alphavantage.co/query",
                params={"function": "GLOBAL_QUOTE", "symbol": "SPY", "apikey": api_key},
                timeout=10,
            )
            quote = resp.json().get("Global Quote", {})
            results["sp500_proxy"] = {
                "price": quote.get("05. price"),
                "change_percent": quote.get("10. change percent"),
            }
        except Exception as e:
            results["sp500_proxy"] = {"error": str(e)}

        try:
            resp = requests.get(
                "https://www.alphavantage.co/query",
                params={"function": "GLOBAL_QUOTE", "symbol": etf_symbol, "apikey": api_key},
                timeout=10,
            )
            quote = resp.json().get("Global Quote", {})
            results["sector_performance"] = {
                "sector": sector, "etf": etf_symbol,
                "price": quote.get("05. price"),
                "change_percent": quote.get("10. change percent"),
            }
        except Exception as e:
            results["sector_performance"] = {"error": str(e)}

        return json.dumps({"market_data": results}, indent=2)

    def _mock_market_data(self, sector: str) -> dict:
        return {
            "market_data": {
                "sp500_proxy": {"price": "512.34", "change_percent": "-0.85%", "note": "mock"},
                "sector_performance": {
                    "sector": sector, "etf": "XLK",
                    "price": "198.21", "change_percent": "-1.20%", "note": "mock"
                },
            }
        }


class NewsAndSentimentTool(BaseTool):
    name: str = "NewsAndSentimentTool"
    description: str = (
        "Searches for recent financial and industry news headlines. Summarises sentiment "
        "and surfaces early warning signals that could escalate project risk."
    )

    # ClassVar so Pydantic does not treat it as a model field
    SENTIMENT_KEYWORDS: ClassVar[Dict[str, List[str]]] = {
        "negative": [
            "crash", "recession", "layoffs", "bankruptcy", "decline", "crisis",
            "inflation surge", "rate hike", "supply chain", "shortage", "tariff",
            "sanctions", "fraud", "lawsuit", "downgrade",
        ],
        "positive": [
            "growth", "expansion", "profit", "surge", "record high", "recovery",
            "investment", "partnership", "innovation", "upgrade", "bull",
        ],
    }

    def _run(self, query: str = "technology market risk 2025") -> str:
        api_key = settings.NEWS_API_KEY
        if not api_key:
            return json.dumps(self._mock_news_data(query))

        try:
            resp = requests.get(
                "https://newsapi.org/v2/everything",
                params={
                    "q": query, "language": "en", "sortBy": "publishedAt",
                    "pageSize": 10, "apiKey": api_key
                },
                timeout=10,
            )
            articles = resp.json().get("articles", [])
            headlines = [
                {"title": a["title"], "source": a["source"]["name"], "published_at": a["publishedAt"]}
                for a in articles[:10]
            ]

            neg_count = sum(
                1 for h in headlines
                for kw in self.SENTIMENT_KEYWORDS["negative"]
                if kw in h["title"].lower()
            )
            pos_count = sum(
                1 for h in headlines
                for kw in self.SENTIMENT_KEYWORDS["positive"]
                if kw in h["title"].lower()
            )
            sentiment = (
                "negative" if neg_count > pos_count
                else "positive" if pos_count > neg_count
                else "neutral"
            )

            return json.dumps({
                "news_sentiment": {
                    "query": query, "sentiment": sentiment,
                    "positive_signals": pos_count, "negative_signals": neg_count,
                    "headlines": headlines,
                }
            }, indent=2)

        except Exception as e:
            return json.dumps({"error": str(e)})

    def _mock_news_data(self, query: str) -> dict:
        return {
            "news_sentiment": {
                "query": query, "sentiment": "negative",
                "positive_signals": 1, "negative_signals": 3,
                "headlines": [
                    {"title": "Tech sector faces headwinds amid rate uncertainty", "source": "Reuters", "note": "mock"},
                    {"title": "Supply chain disruptions continue in Q1 2025", "source": "Bloomberg", "note": "mock"},
                    {"title": "AI investment surges despite broader market decline", "source": "FT", "note": "mock"},
                    {"title": "Layoffs reported at several mid-size tech firms", "source": "TechCrunch", "note": "mock"},
                ],
            }
        }


market_volatility_tool = MarketVolatilityTool()
news_sentiment_tool = NewsAndSentimentTool()