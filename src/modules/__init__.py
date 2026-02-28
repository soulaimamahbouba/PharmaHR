"""Modules métier PharmaHR."""

from src.modules.scheduling import SchedulingModule
from src.modules.leave_management import LeaveManagementModule
from src.modules.compliance import ComplianceModule
from src.modules.forecasting import ForecastingModule
from src.modules.communication import CommunicationModule

__all__ = [
    "SchedulingModule",
    "LeaveManagementModule",
    "ComplianceModule",
    "ForecastingModule",
    "CommunicationModule",
]
