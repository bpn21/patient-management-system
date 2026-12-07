from datetime import datetime, timezone

from app.models.patient import PatientStatus, utc_now_naive


def _to_utc_naive(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def evaluate_patient_status(patient) -> str:
    if isinstance(patient, dict):
        age = patient.get("age")
        name = patient.get("name")
        check_dt = patient.get("check_datetime")
        notes = patient.get("notes")
    else:
        age = patient.age
        name = patient.name
        check_dt = patient.check_datetime
        notes = patient.notes

    if isinstance(check_dt, str):
        dt = datetime.fromisoformat(check_dt.replace("Z", "+00:00"))
        check_dt = _to_utc_naive(dt)
    elif isinstance(check_dt, datetime):
        check_dt = _to_utc_naive(check_dt)

    if age < 0 or age > 120:
        return PatientStatus.FAILED.value

    if len(name.strip()) < 2 or any(char.isdigit() for char in name):
        return PatientStatus.FAILED.value

    if check_dt > utc_now_naive():
        return PatientStatus.FAILED.value

    if notes and "urgent" in notes.lower():
        return PatientStatus.CHECKED.value

    return PatientStatus.PENDING.value
