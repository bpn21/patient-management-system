from sqlalchemy import or_
from app.exception import ValidationError
from app.models.patient import Patient, db, utc_now_nativ
from app.validate import validate_patient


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
    validated_data = validate_patient(data, allow_id=False)
    patient = Patient(**validated_data)
    db.session.add(patient)
    db.session.commit()
    return patient


def update_patient(patient: Patient, data):
    validated_data = validate_patient(data, allow_id=True)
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
        except (ValidationError, ValueError) as exc:
            db.session.rollback()
            failed.append({"item": item, "reason": str(exc)})
        except Exception:
            db.session.rollback()
            failed.append({"item": item, "reason": "Database error while saving item."})

    return {"success": success, "failed": failed}
