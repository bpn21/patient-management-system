from datetime import datetime, timezone

from app.exception import ValidationError
from app.models.patient import BloodGroup, PatientStatus
from app.services.status_rules import evaluate_patient_status

ALLOWED_BLOOD_GROUPS = [bg.value for bg in BloodGroup]


def parse_iso_utc(dt_str):
    if not isinstance(dt_str, str) or not dt_str.strip():
        raise ValueError("'check_datetime' must be a valid ISO 8601 datetime.")

    dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def validate_patient(data, allow_id: bool):
    if not isinstance(data, dict):
        raise ValidationError("Payload must be a JSON object.")

    if not allow_id and "id" in data:
        raise ValidationError("'id' is not allowed.")

    name = data.get("name")
    age = data.get("age")
    notes = data.get("notes")
    blood_group = data.get("blood_group")
    check_datetime = data.get("check_datetime")

    if name is None:
        raise ValidationError("Missing required field: name")

    if not isinstance(name, str):
        raise ValidationError("'name' must be a string.")

    if len(name.strip()) > 100:
        raise ValidationError("'name' must not exceed 100 characters.")

    if age is None:
        raise ValidationError("Missing required field: age")

    if not isinstance(age, int) or isinstance(age, bool):
        raise ValidationError("'age' must be an integer.")

    if notes is not None:
        if not isinstance(notes, str):
            raise ValidationError("'notes' must be a string.")
        notes = notes.strip() or None

    blood_group_enum = None
    if blood_group is not None:
        if not isinstance(blood_group, str) or blood_group not in ALLOWED_BLOOD_GROUPS:
            raise ValidationError(
                f"Invalid blood_group. Allowed: {', '.join(ALLOWED_BLOOD_GROUPS)}"
            )
        blood_group_enum = BloodGroup(blood_group)

    if check_datetime is None:
        raise ValidationError("Missing required field: check_datetime")
    try:
        check_dt = parse_iso_utc(check_datetime)
    except ValueError:
        raise ValidationError("'check_datetime' must be a valid ISO 8601 datetime.")

    prepared = {
        "name": name.strip(),
        "age": age,
        "blood_group": blood_group_enum,
        "notes": notes,
        "check_datetime": check_dt,
    }
    prepared["status"] = PatientStatus(evaluate_patient_status(prepared))
    return prepared
