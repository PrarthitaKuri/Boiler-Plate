import os
import json
import requests
from crewai.tools import BaseTool
from pydantic import Field
from core.config import settings


class EconomicIndicatorTool(BaseTool):
    """
    Fetches macroeconomic indicators that signal market-level risk.
    Pulls from the FRED (Federal Reserve Economic Data) API.

    Indicators tracked:
      - GDP growth rate
      - Inflation (CPI)
      - Unemployment rate
      - Federal Funds Rate
      - Consumer Confidence Index
    """

    name: str = "EconomicIndicatorTool"
    description: str = (
        "Fetches real-time macroeconomic indicators including GDP growth, "
        "inflation (CPI), unemployment rate, federal funds rate, and consumer "
        "confidence. Use this to understand the broader economic environment "
        "that may impact a project's market risk exposure."
    )

    # FRED series IDs for each indicator
    SERIES_MAP: dict = Field(
        default={
            "gdp_growth": "A191RL1Q225SBEA",      # Real GDP growth rate (%)
            "cpi_inflation": "CPIAUCSL",            # Consumer Price Index
            "unemployment": "UNRATE",               # Unemployment rate (%)
            "fed_funds_rate": "FEDFUNDS",           # Federal Funds Rate (%)
            "consumer_confidence": "UMCSENT",       # University of Michigan Sentiment
        }
    )

    def _run(self, indicators: str = "all") -> str:
        """
        Args:
            indicators: Comma-separated indicator names, or "all" for everything.
                        Valid names: gdp_growth, cpi_inflation, unemployment,
                                     fed_funds_rate, consumer_confidence
        Returns:
            JSON string with the latest values and their dates.
        """
        api_key = settings.FRED_API_KEY
        if not api_key:
            return json.dumps(self._mock_economic_data())

        requested = (
            list(self.SERIES_MAP.keys())
            if indicators.strip().lower() == "all"
            else [i.strip() for i in indicators.split(",")]
        )

        results = {}
        for name in requested:
            series_id = self.SERIES_MAP.get(name)
            if not series_id:
                results[name] = {"error": f"Unknown indicator '{name}'"}
                continue
            try:
                resp = requests.get(
                    "https://api.stlouisfed.org/fred/series/observations",
                    params={
                        "series_id": series_id,
                        "api_key": api_key,
                        "file_type": "json",
                        "sort_order": "desc",
                        "limit": 1,
                    },
                    timeout=10,
                )
                resp.raise_for_status()
                obs = resp.json().get("observations", [])
                if obs:
                    results[name] = {
                        "value": obs[0]["value"],
                        "date": obs[0]["date"],
                        "series_id": series_id,
                    }
                else:
                    results[name] = {"error": "No observations returned"}
            except Exception as e:
                results[name] = {"error": str(e)}

        return json.dumps({"economic_indicators": results}, indent=2)

    def _mock_economic_data(self) -> dict:
        """
        Returns realistic mock data when no FRED API key is configured.
        Useful for development and testing.
        """
        return {
            "economic_indicators": {
                "gdp_growth": {"value": "2.8", "date": "2025-01-01", "note": "mock"},
                "cpi_inflation": {"value": "3.1", "date": "2025-02-01", "note": "mock"},
                "unemployment": {"value": "4.0", "date": "2025-02-01", "note": "mock"},
                "fed_funds_rate": {"value": "5.25", "date": "2025-02-01", "note": "mock"},
                "consumer_confidence": {"value": "79.4", "date": "2025-02-01", "note": "mock"},
            }
        }


# Singleton instance imported by agents
economic_indicator_tool = EconomicIndicatorTool()
