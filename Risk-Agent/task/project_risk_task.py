from crewai import Task
from agents.market_agent import market_agent
from agents.status_agent import status_agent
from agents.risk_explainer_agent import risk_explainer_agent
from agents.reporting_agent import reporting_agent


def build_market_analysis_task(project: dict) -> Task:
    return Task(
        description=(
            f"Conduct a comprehensive external market risk analysis for the following project:\n\n"
            f"Project Name : {project.get('name', 'Unknown')}\n"
            f"Industry     : {project.get('industry', 'Not specified')}\n"
            f"Market Region: {project.get('market_region', 'Global')}\n"
            f"Budget       : ${project.get('budget', 0):,.0f}\n\n"
            "1. Use EconomicIndicatorTool to retrieve GDP growth, CPI, unemployment, fed funds rate, consumer confidence.\n"
            "2. Use MarketVolatilityTool to assess current market volatility and sector performance.\n"
            "3. Use NewsAndSentimentTool to search for recent news and derive sentiment.\n"
            "4. Correlate all findings with the project's financial exposure and region.\n"
            "5. Identify early warning signals and quantify the market risk score (0.0–1.0).\n"
            "6. Propose specific mitigation strategies for each identified market risk.\n"
        ),
        expected_output=(
            "A structured market risk intelligence report containing:\n"
            "- market_risk_score: float (0.0–1.0)\n"
            "- economic_snapshot: key indicator values and their risk implication\n"
            "- sector_volatility: current sector ETF trend and interpretation\n"
            "- news_sentiment: overall sentiment, top 3 warning signals\n"
            "- early_warning_signals: list of specific risks detected\n"
            "- mitigation_strategies: list of market-specific mitigations"
        ),
        agent=market_agent,
    )


def build_project_status_task(project: dict) -> Task:
    budget = project.get("budget", 1)
    spent = project.get("spent_to_date", 0)
    projected = project.get("projected_cost") or budget
    burn_pct = (spent / budget) * 100 if budget else 0
    overrun_pct = ((projected - budget) / budget) * 100 if budget else 0

    return Task(
        description=(
            f"Analyse the internal health and operational risk of the following project:\n\n"
            f"Project Name        : {project.get('name', 'Unknown')}\n"
            f"Total Budget        : ${budget:,.0f}\n"
            f"Spent To Date       : ${spent:,.0f} ({burn_pct:.1f}% consumed)\n"
            f"Projected Final Cost: ${projected:,.0f} (+{overrun_pct:.1f}% over budget)\n"
            f"Schedule Delay      : {project.get('delay_days', 0)} days\n"
            f"Team Size           : {project.get('team_size', 0)} people\n"
            f"Key Roles Filled    : {project.get('key_roles_filled', 0)} / {project.get('team_size', 0)}\n"
            f"Recent Resignations : {project.get('recent_resignations', 0)}\n\n"
            "1. Assess budget burn rate and flag if the project is on track financially.\n"
            "2. Evaluate schedule slippage severity.\n"
            "3. Analyse team health: staffing gaps, resignation risk, key-person dependency.\n"
            "4. Identify the top 3-5 internal risk factors sorted by severity.\n"
            "5. Assign an operational_risk_score (0.0-1.0) and financial_risk_score (0.0-1.0).\n"
        ),
        expected_output=(
            "A structured project health report containing:\n"
            "- operational_risk_score: float (0.0-1.0)\n"
            "- financial_risk_score: float (0.0-1.0)\n"
            "- budget_assessment, schedule_assessment, team_assessment\n"
            "- critical_flags: list of issues requiring immediate attention"
        ),
        agent=status_agent,
    )


def build_risk_scoring_task(market_task: Task, status_task: Task, weights: dict = None) -> Task:
    if weights is None:
        weights = {"market": 0.30, "operational": 0.25, "financial": 0.25, "strategic": 0.20}

    return Task(
        description=(
            "Using the market risk analysis and project status analysis as context:\n\n"
            "1. Extract market_risk_score, operational_risk_score, financial_risk_score from prior outputs.\n"
            "2. Derive a strategic_risk_score from goal alignment, competitive threats, regulatory exposure.\n"
            "3. Compute the weighted composite risk score:\n"
            f"   - Market: {weights['market']*100:.0f}%  |  Operational: {weights['operational']*100:.0f}%  "
            f"|  Financial: {weights['financial']*100:.0f}%  |  Strategic: {weights['strategic']*100:.0f}%\n"
            "4. Classify: 0.00-0.39 Low | 0.40-0.69 Medium | 0.70-1.00 High\n"
            "5. List every risk factor with: category, description, score, justification.\n"
            "6. Flag any category exceeding 0.70 as CRITICAL RISK.\n"
            "7. Recommend top 5 mitigation strategies ordered by urgency.\n"
        ),
        expected_output=(
            "- overall_risk_score: float (0.0-1.0)\n"
            "- risk_level: 'Low' | 'Medium' | 'High'\n"
            "- category_scores: { market, operational, financial, strategic }\n"
            "- risk_factors: list of { category, description, score, justification }\n"
            "- critical_flags: categories above 0.70\n"
            "- mitigation_strategies: prioritised action items"
        ),
        agent=risk_explainer_agent,
        context=[market_task, status_task],
    )


def build_report_generation_task(scoring_task: Task, project: dict) -> Task:
    return Task(
        description=(
            f"Generate a professional executive risk report in Markdown for project "
            f"'{project.get('name', 'Unknown')}' using the risk scoring output as context.\n\n"
            "Structure:\n"
            "# Risk Assessment Report — [Project Name]\n"
            "## 🔴/🟡/🟢 Overall Risk Verdict\n"
            "## 📊 Risk Score Breakdown  (table)\n"
            "## ⚠️ Key Risk Factors\n"
            "## 📈 Market Intelligence Summary\n"
            "## 🏗️ Project Health Summary\n"
            "## 🚨 Critical Flags\n"
            "## ✅ Recommended Action Plan  (numbered, with owner role + timeframe)\n"
            "## 📝 Disclaimer\n"
        ),
        expected_output=(
            "A complete, well-formatted Markdown risk report following the specified structure. "
            "Professional tone, suitable for board-level presentation."
        ),
        agent=reporting_agent,
        context=[scoring_task],
    )