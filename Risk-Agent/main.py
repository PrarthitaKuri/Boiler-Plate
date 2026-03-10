import argparse
import uvicorn
from app.routes import app


def run_server():
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


def run_cli(project_id: str):
    from database.connections import SessionLocal, init_db
    from services.workflow_engine import run_risk_prediction_pipeline

    init_db()
    db = SessionLocal()
    try:
        print(f"\n🚀 Running risk prediction pipeline for project: {project_id}\n")
        result = run_risk_prediction_pipeline(project_id=project_id, db=db, save_report=True)
        print("\n" + "=" * 60)
        print(f"  RISK LEVEL  : {result['risk_level']}")
        print(f"  OVERALL SCORE: {result['overall_risk_score']:.2f}")
        print("=" * 60)
        if result.get("report_markdown"):
            print("\n" + result["report_markdown"])
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Risk-Agent")
    parser.add_argument("--mode", choices=["server", "cli"], default="server")
    parser.add_argument("--project-id", type=str)
    args = parser.parse_args()

    if args.mode == "cli":
        if not args.project_id:
            parser.error("--project-id is required in CLI mode")
        run_cli(args.project_id)
    else:
        run_server()