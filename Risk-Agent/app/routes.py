from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

from core.config import settings
from database.connections import init_db, get_db
from database import crud
from schemas.project_schema import ProjectCreate, ProjectUpdate, ProjectResponse
from schemas.risk_schema import RiskReportResponse, RunRiskPredictionRequest, MarketQueryRequest
from services.workflow_engine import run_risk_prediction_pipeline, run_market_chatbot_query

app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION)

app.add_middleware(
    CORSMiddleware, allow_origins=["*"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/health")
def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}

# Projects
@app.post("/projects", response_model=ProjectResponse, status_code=201)
def create_project(data: ProjectCreate, db: Session = Depends(get_db)):
    return crud.create_project(db, data)

@app.get("/projects", response_model=List[ProjectResponse])
def list_projects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_all_projects(db, skip=skip, limit=limit)

@app.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db)):
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@app.put("/projects/{project_id}", response_model=ProjectResponse)
def update_project(project_id: str, data: ProjectUpdate, db: Session = Depends(get_db)):
    project = crud.update_project(db, project_id, data)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@app.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, db: Session = Depends(get_db)):
    if not crud.delete_project(db, project_id):
        raise HTTPException(status_code=404, detail="Project not found")

# Risk Reports
@app.get("/projects/{project_id}/reports", response_model=List[RiskReportResponse])
def get_project_reports(project_id: str, db: Session = Depends(get_db)):
    return crud.get_reports_for_project(db, project_id)

@app.get("/projects/{project_id}/reports/latest", response_model=RiskReportResponse)
def get_latest_report(project_id: str, db: Session = Depends(get_db)):
    report = crud.get_latest_report(db, project_id)
    if not report:
        raise HTTPException(status_code=404, detail="No reports found for this project")
    return report

@app.get("/reports/{report_id}", response_model=RiskReportResponse)
def get_report(report_id: str, db: Session = Depends(get_db)):
    report = crud.get_risk_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report

# Workflow
@app.post("/workflow/run", response_model=RiskReportResponse)
def run_risk_prediction(payload: RunRiskPredictionRequest, db: Session = Depends(get_db)):
    try:
        # Run the pipeline (saves report to DB internally)
        run_risk_prediction_pipeline(
            project_id=payload.project_id, db=db, save_report=payload.save_report
        )
        # Fetch the saved DB record — it has the required id and created_at fields
        report = crud.get_latest_report(db, payload.project_id)
        if not report:
            raise HTTPException(status_code=500, detail="Pipeline ran but report was not saved to database")
        return report
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/workflow/chat")
def market_chatbot(payload: MarketQueryRequest, db: Session = Depends(get_db)):
    try:
        answer = run_market_chatbot_query(
            project_id=payload.project_id, question=payload.question, db=db
        )
        return {"project_id": payload.project_id, "question": payload.question, "answer": answer}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))