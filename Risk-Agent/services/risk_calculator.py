"""
Risk Calculator Service
────────────────────────
Pure utility functions for computing risk scores from raw numeric inputs.
Used by the RiskExplainerAgent's task and independently for quick score estimates.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from core.config import settings


@dataclass
class RiskFactor:
    category: str          # "market" | "operational" | "financial" | "strategic"
    description: str
    score: float           # 0.0 – 1.0
    justification: str
    weight: float = 1.0    # Within-category weight; factors are averaged if equal weight


def compute_category_score(factors: List[RiskFactor], category: str) -> float:
    """
    Computes the weighted average score for a given risk category.
    Returns 0.0 if no factors exist for that category.
    """
    cat_factors = [f for f in factors if f.category == category]
    if not cat_factors:
        return 0.0
    total_weight = sum(f.weight for f in cat_factors)
    weighted_sum = sum(f.score * f.weight for f in cat_factors)
    return weighted_sum / total_weight if total_weight > 0 else 0.0


def compute_overall_risk_score(
    category_scores: Dict[str, float],
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    Computes the weighted composite risk score from category scores.

    Args:
        category_scores: { "market": 0.72, "operational": 0.45, ... }
        weights: Optional override. Defaults to settings values.

    Returns:
        Composite score clamped to [0.0, 1.0]
    """
    if weights is None:
        weights = {
            "market": settings.MARKET_RISK_WEIGHT,
            "operational": settings.OPERATIONAL_RISK_WEIGHT,
            "financial": settings.FINANCIAL_RISK_WEIGHT,
            "strategic": settings.STRATEGIC_RISK_WEIGHT,
        }

    total = sum(
        category_scores.get(cat, 0.0) * w
        for cat, w in weights.items()
    )
    return round(max(0.0, min(1.0, total)), 4)


def classify_risk_level(score: float) -> str:
    """Maps a numeric score to a human-readable risk level."""
    if score >= settings.HIGH_RISK_THRESHOLD:
        return "High"
    elif score >= settings.MEDIUM_RISK_THRESHOLD:
        return "Medium"
    return "Low"


def quick_score_from_project(project: dict) -> Dict[str, float]:
    """
    Heuristic pre-scoring from raw project fields.
    Used to give an instant rough estimate before the full agent pipeline runs.

    Returns:
        { "market": float, "operational": float, "financial": float, "strategic": float,
          "overall": float, "risk_level": str }
    """
    budget = project.get("budget", 1)
    spent = project.get("spent_to_date", 0)
    projected = project.get("projected_cost") or budget
    delay = project.get("delay_days", 0)
    team_size = max(project.get("team_size", 1), 1)
    filled = project.get("key_roles_filled", team_size)
    resigned = project.get("recent_resignations", 0)

    # Financial risk heuristic
    overrun_pct = max(0.0, (projected - budget) / budget)
    burn_pct = spent / budget
    financial = min(1.0, overrun_pct * 1.5 + (burn_pct - 0.5) * 0.5 if burn_pct > 0.5 else overrun_pct)

    # Operational risk heuristic
    vacancy_rate = max(0.0, (team_size - filled) / team_size)
    resign_rate = resigned / team_size
    schedule_risk = min(1.0, delay / 90)   # 90 days → score of 1.0
    operational = min(1.0, vacancy_rate * 0.4 + resign_rate * 0.4 + schedule_risk * 0.2)

    # Market risk — placeholder until agents provide real data
    market = 0.5   # neutral prior; will be overwritten by MarketAnalysisAgent

    # Strategic risk — placeholder
    strategic = 0.4

    category_scores = {
        "market": market,
        "operational": operational,
        "financial": financial,
        "strategic": strategic,
    }
    overall = compute_overall_risk_score(category_scores)

    return {
        **category_scores,
        "overall": overall,
        "risk_level": classify_risk_level(overall),
    }
