"""
PharmaHR Agent — API FastAPI.

Point d'entrée principal de l'application backend.
Expose les endpoints REST pour le chat, les employés,
les plannings, les congés et la conformité.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.agent.core import PharmaHRAgent
from src.modules.compliance import ComplianceModule
from src.modules.forecasting import ForecastingModule
from src.modules.communication import CommunicationModule
from src.services.database_service import db_service
from src.utils.logger import setup_logger

# ─────────────────────────── Logging ─────────────────────────────────────────
logger = setup_logger("pharma_hr", level=logging.INFO)


# ─────────────────────────── Lifespan ────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup & shutdown de l'application."""
    logger.info("🚀 PharmaHR Agent — Démarrage du serveur…")
    db_service.initialize()
    logger.info("✅ Données de démonstration chargées")
    yield
    logger.info("🛑 PharmaHR Agent — Arrêt du serveur")


# ─────────────────────────── FastAPI App ─────────────────────────────────────
app = FastAPI(
    title="PharmaHR Agent — API",
    description=(
        "Assistant RH intelligent pour pharmacies. "
        "Gère plannings, congés, conformité et prévisions via agents IA."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────── Instances ───────────────────────────────────────
agent = PharmaHRAgent()
compliance_module = ComplianceModule()
forecasting_module = ForecastingModule()
communication_module = CommunicationModule()


# ─────────────────────────── Schemas ─────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="Message utilisateur")
    session_id: str = Field(default="default", description="Identifiant de session")


class ChatResponse(BaseModel):
    response: str
    intent: str
    suggestions: list[str] = []
    data: Optional[dict] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class LeaveRequestCreate(BaseModel):
    employee_id: str
    leave_type: str
    start_date: date
    end_date: date
    reason: str = ""
    has_medical_certificate: bool = False


class ApiStatus(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    agent: str = "PharmaHR Agent"
    employees_count: int = 0
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


# ─────────────────────────── Routes — Système ────────────────────────────────
@app.get("/", response_model=ApiStatus, tags=["Système"])
async def root():
    """Statut de l'API."""
    employees = db_service.get_all_employees()
    return ApiStatus(employees_count=len(employees))


@app.get("/health", tags=["Système"])
async def health_check():
    """Vérification de santé."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


# ─────────────────────────── Routes — Chat ───────────────────────────────────
@app.post("/api/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    """
    Envoie un message au PharmaHR Agent et reçoit une réponse.

    L'agent analyse l'intention, route vers le sous-agent approprié
    et retourne une réponse contextualisée.
    """
    try:
        result = agent.process_message(request.message)
        return ChatResponse(
            response=result.get("response", "Désolé, je n'ai pas pu traiter votre demande."),
            intent=result.get("intent", "GENERAL"),
            suggestions=result.get("suggestions", []),
            data=result.get("data"),
        )
    except Exception as e:
        logger.error("Erreur lors du traitement du message : %s", str(e))
        raise HTTPException(status_code=500, detail=f"Erreur interne : {str(e)}")


# ─────────────────────────── Routes — Employés ───────────────────────────────
@app.get("/api/employees", tags=["Employés"])
async def list_employees():
    """Liste tous les employés de la pharmacie."""
    employees = db_service.get_all_employees()
    return {
        "count": len(employees),
        "employees": [
            {
                "id": e.id,
                "full_name": e.full_name,
                "role": e.role.value,
                "contract_type": e.contract_type.value,
                "weekly_hours": e.weekly_hours,
                "is_pharmacist": e.is_pharmacist,
                "email": e.email,
                "phone": e.phone,
            }
            for e in employees
        ],
    }


@app.get("/api/employees/{employee_id}", tags=["Employés"])
async def get_employee(employee_id: str):
    """Détail d'un employé."""
    emp = db_service.get_employee(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail=f"Employé '{employee_id}' non trouvé.")
    return emp.model_dump(mode="json")


# ─────────────────────────── Routes — Plannings ──────────────────────────────
@app.get("/api/schedules", tags=["Plannings"])
async def get_schedules(
    date_str: Optional[str] = Query(None, alias="date", description="Date YYYY-MM-DD"),
):
    """Récupère les plannings. Si date fournie, filtre par jour."""
    if date_str:
        try:
            target = date.fromisoformat(date_str)
        except ValueError:
            raise HTTPException(status_code=400, detail="Format de date invalide. Utilisez YYYY-MM-DD.")
        shifts = db_service.get_schedules_for_date(target)
        return {
            "date": date_str,
            "shifts_count": len(shifts),
            "shifts": [s.model_dump(mode="json") for s in shifts],
        }

    schedules = db_service.get_all_schedules()
    return {
        "count": len(schedules),
        "schedules": [s.model_dump(mode="json") for s in schedules],
    }


# ─────────────────────────── Routes — Congés ─────────────────────────────────
@app.get("/api/leaves", tags=["Congés"])
async def list_leaves(
    status: Optional[str] = Query(None, description="Filtrer par statut"),
    employee_id: Optional[str] = Query(None, description="Filtrer par employé"),
):
    """Liste les demandes de congé."""
    leaves = db_service.get_all_leave_requests()

    if status:
        leaves = [lr for lr in leaves if lr.status.value == status]
    if employee_id:
        leaves = [lr for lr in leaves if lr.employee_id == employee_id]

    return {
        "count": len(leaves),
        "leaves": [lr.model_dump(mode="json") for lr in leaves],
    }


@app.post("/api/leaves", tags=["Congés"])
async def create_leave_request(request: LeaveRequestCreate):
    """
    Crée une nouvelle demande de congé.

    La demande est automatiquement évaluée par le moteur de décision.
    """
    from src.modules.leave_management import LeaveManagementModule
    from src.models.leave import LeaveRequest, LeaveType, LeaveStatus

    try:
        leave_type = LeaveType(request.leave_type)
    except ValueError:
        valid_types = [lt.value for lt in LeaveType]
        raise HTTPException(
            status_code=400,
            detail=f"Type de congé invalide. Types valides : {valid_types}",
        )

    emp = db_service.get_employee(request.employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail=f"Employé '{request.employee_id}' non trouvé.")

    leave_req = LeaveRequest(
        employee_id=request.employee_id,
        employee_name=emp.full_name,
        leave_type=leave_type,
        start_date=request.start_date,
        end_date=request.end_date,
        reason=request.reason,
        medical_certificate=request.has_medical_certificate,
    )

    lm = LeaveManagementModule()
    result = lm.process_leave_request(leave_req)

    return result


# ─────────────────────────── Routes — Conformité ─────────────────────────────
@app.get("/api/compliance", tags=["Conformité"])
async def run_compliance_check():
    """Exécute un audit complet de conformité."""
    report = compliance_module.run_full_check()
    return {
        "overall_score": report.overall_score,
        "total_checks": len(report.checks),
        "passed": len(report.passed_checks),
        "warnings": report.warnings,
        "critical_issues": report.critical_issues,
        "summary": report.summary,
        "checks": [c.model_dump(mode="json") for c in report.checks],
    }


# ─────────────────────────── Routes — Prévisions ────────────────────────────
@app.get("/api/forecasting", tags=["Prévisions"])
async def get_forecast(
    start_date: Optional[str] = Query(None, description="Date de début (YYYY-MM-DD)"),
    days: int = Query(7, ge=1, le=90, description="Nombre de jours"),
):
    """Génère une prévision des besoins en personnel."""
    if start_date:
        try:
            target = date.fromisoformat(start_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Format de date invalide.")
    else:
        target = date.today()

    return forecasting_module.generate_forecast(target, days)


@app.get("/api/forecasting/monthly", tags=["Prévisions"])
async def get_monthly_outlook(
    month: int = Query(..., ge=1, le=12, description="Mois (1-12)"),
    year: int = Query(..., ge=2024, le=2030, description="Année"),
):
    """Résumé prévisionnel mensuel."""
    return forecasting_module.get_monthly_outlook(month, year)


# ─────────────────────────── Routes — Communication ──────────────────────────
@app.post("/api/communication/announcement", tags=["Communication"])
async def create_announcement(
    title: str = Query(..., description="Titre de l'annonce"),
    content: str = Query(..., description="Contenu"),
    priority: str = Query("normal", description="Priorité: normal, important, urgent"),
):
    """Génère une annonce d'équipe."""
    text = communication_module.generate_team_announcement(title, content, priority)
    return {"announcement": text}


@app.get("/api/communication/digest", tags=["Communication"])
async def get_weekly_digest(
    week_start: Optional[str] = Query(None, description="Lundi de la semaine (YYYY-MM-DD)"),
):
    """Génère le digest hebdomadaire."""
    if week_start:
        try:
            target = date.fromisoformat(week_start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Format de date invalide.")
    else:
        today = date.today()
        target = today - __import__("datetime").timedelta(days=today.weekday())

    return {"digest": communication_module.generate_weekly_team_digest(target)}


# ─────────────────────────── Point d'entrée ──────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
