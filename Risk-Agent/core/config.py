import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # App
    APP_NAME: str = "Risk-Agent API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # LLM
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini/gemini-2.5-flash")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./risk_agent.db")

    # External APIs
    ALPHA_VANTAGE_API_KEY: str = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    NEWS_API_KEY: str = os.getenv("NEWS_API_KEY", "")
    FRED_API_KEY: str = os.getenv("FRED_API_KEY", "")  # Federal Reserve Economic Data

    # Risk Weights (must sum to 1.0)
    MARKET_RISK_WEIGHT: float = float(os.getenv("MARKET_RISK_WEIGHT", "0.30"))
    OPERATIONAL_RISK_WEIGHT: float = float(os.getenv("OPERATIONAL_RISK_WEIGHT", "0.25"))
    FINANCIAL_RISK_WEIGHT: float = float(os.getenv("FINANCIAL_RISK_WEIGHT", "0.25"))
    STRATEGIC_RISK_WEIGHT: float = float(os.getenv("STRATEGIC_RISK_WEIGHT", "0.20"))

    # Thresholds
    HIGH_RISK_THRESHOLD: float = float(os.getenv("HIGH_RISK_THRESHOLD", "0.70"))
    MEDIUM_RISK_THRESHOLD: float = float(os.getenv("MEDIUM_RISK_THRESHOLD", "0.40"))


settings = Settings()
