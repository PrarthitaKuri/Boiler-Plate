from sqlalchemy.orm import Session
from database.models import Project, RiskReport
from schemas.project_schema import ProjectCreate, ProjectUpdate
from schemas.risk_schema import RiskReportCreate
from typing import List, Optional


# ─── Project CRUD ────────────────────────────────────────────────────────────

def create_project(db: Session, data: ProjectCreate) -> Project:
    project = Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def get_project(db: Session, project_id: str) -> Optional[Project]:
    return db.query(Project).filter(Project.id == project_id).first()


def get_all_projects(db: Session, skip: int = 0, limit: int = 100) -> List[Project]:
    return db.query(Project).filter(Project.is_active == True).offset(skip).limit(limit).all()


def update_project(db: Session, project_id: str, data: ProjectUpdate) -> Optional[Project]:
    project = get_project(db, project_id)
    if not project:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project_id: str) -> bool:
    project = get_project(db, project_id)
    if not project:
        return False
    project.is_active = False   # Soft delete
    db.commit()
    return True


# ─── RiskReport CRUD ─────────────────────────────────────────────────────────

def create_risk_report(db: Session, data: RiskReportCreate) -> RiskReport:
    report = RiskReport(**data.model_dump())
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def get_risk_report(db: Session, report_id: str) -> Optional[RiskReport]:
    return db.query(RiskReport).filter(RiskReport.id == report_id).first()


def get_reports_for_project(db: Session, project_id: str) -> List[RiskReport]:
    return (
        db.query(RiskReport)
        .filter(RiskReport.project_id == project_id)
        .order_by(RiskReport.created_at.desc())
        .all()
    )


def get_latest_report(db: Session, project_id: str) -> Optional[RiskReport]:
    return (
        db.query(RiskReport)
        .filter(RiskReport.project_id == project_id)
        .order_by(RiskReport.created_at.desc())
        .first()
    )
