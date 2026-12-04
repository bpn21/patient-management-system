import logging
from datetime import datetime, timezone
from sqlalchemy import or_

from app.models.patient import BloodGroup, Patient, PatientStatus, db, utc_now_nativ

ALLOWED_BLOOD_GROUPS = [bg.value for bg in BloodGroup]


def parse_iso_utc(dt_str):
    if not isinstance(dt_str, str) or not dt_str.strip():
        raise ValueError("'check_datetime' must be a valid ISO 8601 datetime.")

    dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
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
        check_dt = parse_iso_utc(check_dt)

    if age < 0 or age > 120:
        return PatientStatus.FAILED.value

    if len(name) < 2 or any(char.isdigit() for char in name):
        return PatientStatus.FAILED.value

    if check_dt > utc_now_nativ():
        return PatientStatus.FAILED.value

    if notes and "urgent" in notes.lower():
        return PatientStatus.CHECKED.value

    return PatientStatus.PENDING.value


def validate_payload(data, allow_id: bool):
    if not isinstance(data, dict):
        raise ValueError("Payload must be a JSON object.")

    if not allow_id and "id" in data:
        raise ValueError("Client-supplied 'id' is not allowed.")

    required_fields = ("name", "age", "check_datetime")
    for field in required_fields:
        if field not in data or data[field] is None:
            raise ValueError(f"Missing required field: {field}")

    if not isinstance(data["name"], str):
        raise ValueError("'name' must be a string.")
    if len(data["name"]) > 100:
        raise ValueError("'name' must not exceed 100 characters.")

    if not isinstance(data["age"], int) or isinstance(data["age"], bool):
        raise ValueError("'age' must be an integer.")

    notes = data.get("notes")
    if notes is not None and not isinstance(notes, str):
        raise ValueError("'notes' must be a string.")

    blood_group = data.get("blood_group")
    if blood_group is not None:
        if not isinstance(blood_group, str) or blood_group not in ALLOWED_BLOOD_GROUPS:
            raise ValueError(
                f"Invalid blood_group. Allowed: {', '.join(ALLOWED_BLOOD_GROUPS)}"
            )
        blood_group_enum = BloodGroup(blood_group)
    else:
        blood_group_enum = None

    try:
        check_dt = parse_iso_utc(data["check_datetime"])
    except ValueError:
        raise ValueError("'check_datetime' must be a valid ISO 8601 datetime.")

    prepared = {
        "name": data["name"],
        "age": data["age"],
        "blood_group": blood_group_enum,
        "notes": notes,
        "check_datetime": check_dt,
    }
    prepared["status"] = PatientStatus(evaluate_patient_status(prepared))
    return prepared


def get_all_patients():
    return Patient.query.order_by(Patient.id.asc()).all()


def get_cursor_patients(
    search=None,
    cursor=None,
    limit=5,
    direction="next",
):
    limit = max(1, min(int(limit or 5), 100))
    direction = direction if direction in ("next", "prev") else "next"

    query = Patient.query

    if isinstance(search, str) and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Patient.name.ilike(term),
                Patient.notes.ilike(term),
            )
        )

    if cursor is not None and direction == "prev":
        rows = (
            query.filter(Patient.id < cursor)
            .order_by(Patient.id.desc())
            .limit(limit + 1)
            .all()
        )
        has_prev = len(rows) > limit
        items = rows[:limit]
        items.reverse()
        has_next = bool(items and query.filter(Patient.id > items[-1].id).first())
    elif cursor is not None and direction == "next":
        rows = (
            query.filter(Patient.id > cursor)
            .order_by(Patient.id.asc())
            .limit(limit + 1)
            .all()
        )
        has_next = len(rows) > limit
        items = rows[:limit]
        has_prev = bool(items and query.filter(Patient.id < items[0].id).first())
    else:
        rows = query.order_by(Patient.id.asc()).limit(limit + 1).all()
        has_next = len(rows) > limit
        items = rows[:limit]
        has_prev = False

    return {
        "items": [p.to_dict() for p in items],
        "next_cursor": items[-1].id if items else None,
        "prev_cursor": items[0].id if items else None,
        "has_next": has_next,
        "has_prev": has_prev,
    }


def get_patient_by_id(patient_id):
    return db.session.get(Patient, patient_id)


def create_patient(data):
    validated_data = validate_payload(data, allow_id=False)
    patient = Patient(**validated_data)
    db.session.add(patient)
    db.session.commit()
    return patient


def update_patient(patient: Patient, data):
    validated_data = validate_payload(data, allow_id=True)
    patient.name = validated_data["name"]
    patient.age = validated_data["age"]
    patient.blood_group = validated_data["blood_group"]
    patient.notes = validated_data["notes"]
    patient.check_datetime = validated_data["check_datetime"]
    patient.status = validated_data["status"]
    patient.updated_at = utc_now_nativ()
    db.session.commit()
    return patient


def delete_patient(patient):
    if isinstance(patient, int):
        patient = get_patient_by_id(patient)
    if patient:
        db.session.delete(patient)
        db.session.commit()
    return patient


def batch_upsert_patients(items):
    if not isinstance(items, list):
        raise ValueError("Request body must be a JSON list.")

    success, failed = [], []
    for item in items:
        try:
            if not isinstance(item, dict):
                raise ValueError("Each batch item must be a JSON object.")

            if "id" in item:
                if not isinstance(item["id"], int) or isinstance(item["id"], bool):
                    raise ValueError("'id' must be an integer.")
                patient = get_patient_by_id(item["id"])
                if not patient:
                    failed.append({"item": item, "reason": "Patient not found"})
                    continue
                updated = update_patient(patient, item)
                success.append(updated.to_dict())
            else:
                created = create_patient(item)
                success.append(created.to_dict())
        except ValueError as exc:
            db.session.rollback()
            failed.append({"item": item, "reason": str(exc)})
        except Exception:
            db.session.rollback()
            logging.exception("Database error during batch_upsert_patients")
            failed.append({"item": item, "reason": "Database error while saving item."})

    return {"success": success, "failed": failed}
