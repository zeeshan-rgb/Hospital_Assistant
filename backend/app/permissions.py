"""Who may do what. Routes ask for a permission, never for a role name, so this table is the whole answer.

A permission says what a kind of user may attempt. Which patient's data they then reach is decided
separately, by ownership, the care relationship and consent.
"""
from .config import get_settings

# role -> the switchable module it belongs to (None: part of the core application)
ROLES: dict[str, str | None] = {
    "patient": None, "doctor": None, "admin": None,
    "nurse": "nursing", "receptionist": "reception", "lab_technician": "laboratory",
    "pharmacist": "pharmacy", "billing_officer": "billing", "operations_manager": "operations",
    "caregiver": "caregiver",
}
STAFF_ROLES = ("nurse", "receptionist", "lab_technician", "pharmacist", "billing_officer",
               "operations_manager", "caregiver")  # accounts an administrator creates

PERMISSIONS: dict[str, set[str]] = {
    "patient.self": {"patient"},
    "doctor.clinical": {"doctor"},
    "appointment.own": {"patient", "doctor", "admin"},  # list and cancel, limited to their own rows
    "appointment.reschedule": {"patient", "admin"},
    "reception.view": {"receptionist"},
    "reception.manage": {"receptionist"},
    "nursing.intake": {"nurse"},
    "queue.board": {"receptionist", "nurse"},
    "lab.work": {"lab_technician"},
    "pharmacy.work": {"pharmacist"},
    "ward.view": {"nurse"},
    "billing.work": {"billing_officer"},
    "family.view": {"caregiver"},
    "operations.view": {"operations_manager", "admin"},
    "admin.manage": {"admin"},
    "registers.use": {"doctor", "admin", "nurse", "receptionist", "lab_technician", "pharmacist",
                      "billing_officer", "operations_manager"},
    "library.read": {"doctor", "admin"},
    "call.join": {"patient", "doctor"},
}


def enabled(role: str) -> bool:
    """False when the module this role works in is switched off."""
    module = ROLES[role]
    return module is None or module in get_settings().modules
