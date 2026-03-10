from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class RiskReportCreate(BaseModel):
    project_id: str
    overall_risk_score: float = Field(..., ge=0.0, le=1.0)
    market_risk_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    operational_risk_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    financial_risk_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    strategic_risk_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    risk_level: str                               # "Low" | "Medium" | "High"
    market_analysis: Optional[Dict[str, Any]] = None
    status_analysis: Optional[Dict[str, Any]] = None
    risk_factors: Optional[List[Dict[str, Any]]] = None
    mitigation_strategies: Optional[List[str]] = None
    report_markdown: Optional[str] = None


class RiskReportResponse(BaseModel):
    id: str
    project_id: str
    overall_risk_score: float
    market_risk_score: Optional[float]
    operational_risk_score: Optional[float]
    financial_risk_score: Optional[float]
    strategic_risk_score: Optional[float]
    risk_level: str
    market_analysis: Optional[Dict[str, Any]]
    status_analysis: Optional[Dict[str, Any]]
    risk_factors: Optional[List[Dict[str, Any]]]
    mitigation_strategies: Optional[List[str]]
    report_markdown: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class RunRiskPredictionRequest(BaseModel):
    """Payload sent by the frontend when the user clicks 'Run Risk Predictions'."""
    project_id: str
    save_report: bool = True


class MarketQueryRequest(BaseModel):
    """Chatbot query routed to the Market Analysis Agent."""
    project_id: str
    question: str = Field(..., min_length=3)
