from sqlalchemy import (
    Column, String, Float, Integer, Boolean,
    DateTime, Text, ForeignKey, JSON
)
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import uuid

Base = declarative_base()


def generate_uuid():
    return str(uuid.uuid4())


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Financial fields
    budget = Column(Float, nullable=False)           # Total budget in USD
    spent_to_date = Column(Float, default=0.0)       # Amount spent so far
    projected_cost = Column(Float, nullable=True)    # Latest projected final cost

    # Timeline fields
    start_date = Column(DateTime, nullable=True)
    expected_end_date = Column(DateTime, nullable=True)
    actual_end_date = Column(DateTime, nullable=True)
    delay_days = Column(Integer, default=0)

    # Team fields
    team_size = Column(Integer, default=1)
    key_roles_filled = Column(Integer, default=0)    # How many critical roles are staffed
    recent_resignations = Column(Integer, default=0)

    # Industry / market context
    industry = Column(String(100), nullable=True)    # e.g. "fintech", "healthcare"
    market_region = Column(String(100), nullable=True)  # e.g. "US", "EU"

    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    risk_reports = relationship("RiskReport", back_populates="project", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Project id={self.id} name={self.name}>"


class RiskReport(Base):
    __tablename__ = "risk_reports"

    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)

    # Scores (0.0 – 1.0 scale)
    overall_risk_score = Column(Float, nullable=False)
    market_risk_score = Column(Float, nullable=True)
    operational_risk_score = Column(Float, nullable=True)
    financial_risk_score = Column(Float, nullable=True)
    strategic_risk_score = Column(Float, nullable=True)

    # Risk level label derived from score
    risk_level = Column(String(10), nullable=False)   # "Low" | "Medium" | "High"

    # Agent outputs stored as JSON blobs
    market_analysis = Column(JSON, nullable=True)       # Output from MarketAnalysisAgent
    status_analysis = Column(JSON, nullable=True)       # Output from StatusAgent
    risk_factors = Column(JSON, nullable=True)          # Identified risk factors list
    mitigation_strategies = Column(JSON, nullable=True) # Suggested mitigations

    # Full narrative report (markdown)
    report_markdown = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="risk_reports")

    def __repr__(self):
        return f"<RiskReport id={self.id} project_id={self.project_id} score={self.overall_risk_score}>"
