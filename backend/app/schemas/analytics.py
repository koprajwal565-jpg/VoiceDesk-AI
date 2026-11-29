from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_customers: int
    total_appointments: int
    upcoming_appointments: int
    completed_appointments: int
    cancelled_appointments: int
    receptionist_sessions: int
    human_handoffs: int
    unresolved_handoffs: int
    usage_input_units: int
    usage_output_units: int
