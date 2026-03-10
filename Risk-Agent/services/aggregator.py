"""
Aggregator Service
──────────────────
Parses and normalises the raw text/JSON outputs from CrewAI agents
into clean Python dicts ready for database persistence and API responses.
"""
import json
import re
from typing import Any, Dict, Optional


def _extract_float(text: str, key: str, default: float = 0.5) -> float:
    patterns = [
        rf'"{key}"\s*:\s*([0-9.]+)',
        rf'{key}\s*:\s*([0-9.]+)',
        rf'{key.replace("_", " ")}\s*[:\-]\s*([0-9.]+)',
    ]
    for pat in patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            try:
                return max(0.0, min(1.0, float(match.group(1))))
            except ValueError:
                continue
    return default


def _extract_risk_level(text: str, score: float) -> str:
    for level in ["High", "Medium", "Low"]:
        if level.lower() in text.lower():
            return level
    if score >= 0.70:
        return "High"
    elif score >= 0.40:
        return "Medium"
    return "Low"


def _try_parse_json(text: str) -> Optional[Dict]:
    clean = re.sub(r"```(?:json)?", "", text).strip()
    try:
        return json.loads(clean)
    except (json.JSONDecodeError, ValueError):
        return None


def _normalise_mitigations(raw: Any) -> list:
    """
    Converts mitigation_strategies to a flat list of strings.
    Handles two formats the agent might return:
      - List of strings: ["do this", "do that"]
      - List of dicts:   [{"urgency": 1, "strategy": "do this"}, ...]
    """
    if not raw:
        return []
    result = []
    for item in raw:
        if isinstance(item, str):
            result.append(item)
        elif isinstance(item, dict):
            # Extract the strategy text from the dict
            strategy = item.get("strategy") or item.get("description") or str(item)
            urgency = item.get("urgency", "")
            if urgency:
                result.append(f"{urgency}. {strategy}")
            else:
                result.append(strategy)
    return result


def parse_market_analysis(raw_output: str) -> Dict[str, Any]:
    parsed = _try_parse_json(raw_output)
    if parsed:
        return parsed
    return {
        "market_risk_score": _extract_float(raw_output, "market_risk_score"),
        "raw_output": raw_output,
        "parse_method": "regex_fallback",
    }


def parse_status_analysis(raw_output: str) -> Dict[str, Any]:
    parsed = _try_parse_json(raw_output)
    if parsed:
        return parsed
    return {
        "operational_risk_score": _extract_float(raw_output, "operational_risk_score"),
        "financial_risk_score": _extract_float(raw_output, "financial_risk_score"),
        "raw_output": raw_output,
        "parse_method": "regex_fallback",
    }


def parse_risk_scores(raw_output: str) -> Dict[str, Any]:
    parsed = _try_parse_json(raw_output)
    if parsed:
        overall = parsed.get("overall_risk_score", 0.5)
        return {
            "overall_risk_score": overall,
            "risk_level": parsed.get("risk_level", _extract_risk_level(raw_output, overall)),
            "market_risk_score": parsed.get("category_scores", {}).get("market"),
            "operational_risk_score": parsed.get("category_scores", {}).get("operational"),
            "financial_risk_score": parsed.get("category_scores", {}).get("financial"),
            "strategic_risk_score": parsed.get("category_scores", {}).get("strategic"),
            "risk_factors": parsed.get("risk_factors", []),
            # ← normalise here so dicts become strings
            "mitigation_strategies": _normalise_mitigations(parsed.get("mitigation_strategies", [])),
        }

    overall = _extract_float(raw_output, "overall_risk_score")
    return {
        "overall_risk_score": overall,
        "risk_level": _extract_risk_level(raw_output, overall),
        "market_risk_score": _extract_float(raw_output, "market_risk_score", None),
        "operational_risk_score": _extract_float(raw_output, "operational_risk_score", None),
        "financial_risk_score": _extract_float(raw_output, "financial_risk_score", None),
        "strategic_risk_score": _extract_float(raw_output, "strategic_risk_score", None),
        "risk_factors": [],
        "mitigation_strategies": [],
        "raw_output": raw_output,
        "parse_method": "regex_fallback",
    }


def aggregate_crew_outputs(crew_result: Any) -> Dict[str, Any]:
    tasks_output = getattr(crew_result, "tasks_output", [])
    market_raw = tasks_output[0].raw if len(tasks_output) > 0 else ""
    status_raw = tasks_output[1].raw if len(tasks_output) > 1 else ""
    scoring_raw = tasks_output[2].raw if len(tasks_output) > 2 else ""
    report_md   = tasks_output[3].raw if len(tasks_output) > 3 else ""

    market_data = parse_market_analysis(market_raw)
    status_data = parse_status_analysis(status_raw)
    scores      = parse_risk_scores(scoring_raw)

    return {
        "overall_risk_score":      scores["overall_risk_score"],
        "risk_level":              scores["risk_level"],
        "market_risk_score":       scores.get("market_risk_score") or market_data.get("market_risk_score"),
        "operational_risk_score":  scores.get("operational_risk_score") or status_data.get("operational_risk_score"),
        "financial_risk_score":    scores.get("financial_risk_score") or status_data.get("financial_risk_score"),
        "strategic_risk_score":    scores.get("strategic_risk_score"),
        "market_analysis":         market_data,
        "status_analysis":         status_data,
        "risk_factors":            scores.get("risk_factors", []),
        "mitigation_strategies":   scores.get("mitigation_strategies", []),
        "report_markdown":         report_md,
    }