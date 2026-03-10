"""
Workflow Engine
────────────────
The central assembly line of the Risk-Agent application.

Pipeline:
  Step 1 — Load project data
  Step 2 — Run MarketAnalysisAgent       (external intelligence)
  Step 3 — Run StatusAgent              (internal project health)
  Step 4 — Run RiskExplainerAgent       (scoring + classification)
  Step 5 — Run ReportingAgent           (executive markdown report)
  Step 6 — Aggregate and persist results
"""

import logging
from typing import Optional
from sqlalchemy.orm import Session

from crewai import Crew, Process

from agents.market_agent import market_agent
from agents.status_agent import status_agent
from agents.risk_explainer_agent import risk_explainer_agent
from agents.reporting_agent import reporting_agent

from task.project_risk_task import (
    build_market_analysis_task,
    build_project_status_task,
    build_risk_scoring_task,
    build_report_generation_task,
)

from services.aggregator import aggregate_crew_outputs
from services.risk_calculator import quick_score_from_project

from database import crud
from database.models import Project, RiskReport
from schemas.risk_schema import RiskReportCreate

logger = logging.getLogger(__name__)


def _project_to_dict(project: Project) -> dict:
    """Converts a SQLAlchemy Project ORM object to a plain dict for agent tasks."""
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "budget": project.budget,
        "spent_to_date": project.spent_to_date,
        "projected_cost": project.projected_cost,
        "start_date": str(project.start_date) if project.start_date else None,
        "expected_end_date": str(project.expected_end_date) if project.expected_end_date else None,
        "delay_days": project.delay_days,
        "team_size": project.team_size,
        "key_roles_filled": project.key_roles_filled,
        "recent_resignations": project.recent_resignations,
        "industry": project.industry,
        "market_region": project.market_region,
    }


def run_risk_prediction_pipeline(
    project_id: str,
    db: Session,
    save_report: bool = True,
    weights: Optional[dict] = None,
) -> dict:
    """
    Main entry point. Called when the user clicks "Run Risk Predictions" in the frontend.

    Steps:
      1. Load project from DB
      2. Build all four agent tasks
      3. Kick off the CrewAI pipeline (sequential process)
      4. Aggregate outputs
      5. Persist the RiskReport to DB (if save_report=True)
      6. Return the aggregated result dict

    Args:
        project_id : UUID of the project to analyse
        db         : SQLAlchemy DB session (from FastAPI dependency injection)
        save_report: Whether to persist the result to the database
        weights    : Optional custom risk category weights

    Returns:
        Aggregated result dict (matches RiskReportResponse schema)

    Raises:
        ValueError  : If the project is not found
        RuntimeError: If the CrewAI pipeline fails
    """
    # ── Step 1: Load project ─────────────────────────────────────────────────
    project = crud.get_project(db, project_id)
    if not project:
        raise ValueError(f"Project '{project_id}' not found.")

    project_dict = _project_to_dict(project)
    logger.info(f"[WorkflowEngine] Starting risk pipeline for project: {project.name}")

    # Quick heuristic pre-score (for logging / UI progress feedback)
    quick_estimate = quick_score_from_project(project_dict)
    logger.info(
        f"[WorkflowEngine] Quick heuristic estimate → "
        f"Overall: {quick_estimate['overall']:.2f} ({quick_estimate['risk_level']})"
    )

    # ── Step 2 & 3: Build tasks ──────────────────────────────────────────────
    market_task = build_market_analysis_task(project_dict)
    status_task = build_project_status_task(project_dict)

    # ── Step 4: Risk scoring depends on both market + status ─────────────────
    scoring_task = build_risk_scoring_task(market_task, status_task, weights)

    # ── Step 5: Report generation depends on scoring ─────────────────────────
    report_task = build_report_generation_task(scoring_task, project_dict)

    # ── Step 6: Assemble and run the Crew ────────────────────────────────────
    crew = Crew(
        agents=[market_agent, status_agent, risk_explainer_agent, reporting_agent],
        tasks=[market_task, status_task, scoring_task, report_task],
        process=Process.sequential,   # Tasks run in order; context flows forward
        verbose=True,
    )

    try:
        crew_result = crew.kickoff()
    except Exception as exc:
        logger.exception(f"[WorkflowEngine] CrewAI pipeline failed: {exc}")
        raise RuntimeError(f"Risk prediction pipeline failed: {exc}") from exc

    # ── Step 7: Aggregate outputs ─────────────────────────────────────────────
    aggregated = aggregate_crew_outputs(crew_result)
    aggregated["project_id"] = project_id

    logger.info(
        f"[WorkflowEngine] Pipeline complete → "
        f"Score: {aggregated['overall_risk_score']:.2f} | "
        f"Level: {aggregated['risk_level']}"
    )

    # ── Step 8: Persist to DB ─────────────────────────────────────────────────
    if save_report:
        report_data = RiskReportCreate(**aggregated)
        crud.create_risk_report(db, report_data)
        logger.info(f"[WorkflowEngine] Risk report saved to DB for project {project_id}")

    return aggregated


def run_market_chatbot_query(
    project_id: str,
    question: str,
    db: Session,
) -> str:
    """
    Handles a user chatbot question routed to the MarketAnalysisAgent.
    Used by the frontend chat interface for market-related queries.

    Args:
        project_id: UUID of the relevant project
        question  : User's natural language question
        db        : DB session

    Returns:
        Agent's response as a string
    """
    from crewai import Task

    project = crud.get_project(db, project_id)
    if not project:
        raise ValueError(f"Project '{project_id}' not found.")

    project_dict = _project_to_dict(project)

    chat_task = Task(
        description=(
            f"A user has asked the following market-related question about the project "
            f"'{project_dict['name']}' (Industry: {project_dict.get('industry', 'unspecified')}, "
            f"Region: {project_dict.get('market_region', 'global')}):\n\n"
            f"Question: {question}\n\n"
            "Use your tools to gather any relevant live data needed to answer accurately. "
            "Give a concise, well-structured, and data-backed response."
        ),
        expected_output=(
            "A clear, accurate, and data-backed answer to the user's question. "
            "Include relevant data points from your tools where applicable. "
            "Keep the response concise (under 300 words)."
        ),
        agent=market_agent,
    )

    crew = Crew(
        agents=[market_agent],
        tasks=[chat_task],
        process=Process.sequential,
        verbose=False,
    )

    result = crew.kickoff()
    return result.raw if hasattr(result, "raw") else str(result)
