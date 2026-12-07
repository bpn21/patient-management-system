from sqlalchemy import or_
from app.exception import ValidationError
from app.models.patient import Patient, db, utc_now_naive
from app.validate import validate_patient


def get_cursor_patients(
    search=None,
    cursor=None,
    per_page=5,
    direction="next",
):
    per_page = max(1, min(int(per_page or 5), 100))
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
            query.filter(Patient.id > cursor)
            .order_by(Patient.id.asc())
            .limit(per_page + 1)
            .all()
        )
        has_prev = len(rows) > per_page
        items = rows[:per_page]
        items.reverse()
        has_next = bool(items and query.filter(Patient.id < items[-1].id).first())
    elif cursor is not None and direction == "next":
        rows = (
            query.filter(Patient.id < cursor)
            .order_by(Patient.id.desc())
            .limit(per_page + 1)
            .all()
        )
        has_next = len(rows) > per_page
        items = rows[:per_page]
        has_prev = bool(items and query.filter(Patient.id > items[0].id).first())
    else:
        rows = query.order_by(Patient.id.desc()).limit(per_page + 1).all()
        has_next = len(rows) > per_page
        items = rows[:per_page]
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
    try:
        db.session.add(patient)
        db.session.commit()
        return patient
    except Exception:
        db.session.rollback()
        raise


def update_patient(patient: Patient, data):
    validated_data = validate_patient(data, allow_id=True)
    try:
        patient.name = validated_data["name"]
        patient.age = validated_data["age"]
        patient.blood_group = validated_data["blood_group"]
        patient.notes = validated_data["notes"]
        patient.check_datetime = validated_data["check_datetime"]
        patient.status = validated_data["status"]
        patient.updated_at = utc_now_naive()
        db.session.commit()
        return patient
    except Exception:
        db.session.rollback()
        raise


def delete_patient(patient):
    if isinstance(patient, int):
        patient = get_patient_by_id(patient)
    if patient:
        try:
            db.session.delete(patient)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
    return patient


def batch_upsert_patients(items):
    if not isinstance(items, list):
        raise ValidationError("Request body must be a JSON list.")

    saved_patients = []
    failed = []

    for item in items:
        try:
            if not isinstance(item, dict):
                failed.append({"item": item, "reason": "Item must be a JSON object."})
                continue

            patient_id = item.get("id")
            if patient_id is not None:
                patient = get_patient_by_id(patient_id)
                if not patient:
                    failed.append({"item": item, "reason": "Patient not found"})
                    continue
                data = validate_patient(item, allow_id=True)
                for key, value in data.items():
                    setattr(patient, key, value)
                patient.updated_at = utc_now_naive()
                db.session.commit()
                saved_patients.append(patient.to_dict())
            else:
                data = validate_patient(item, allow_id=True)
                patient = Patient(**data)
                db.session.add(patient)
                db.session.commit()
                saved_patients.append(patient.to_dict())
        except Exception as exc:
            db.session.rollback()
            failed.append({"item": item, "reason": str(exc)})

    return {"success": saved_patients, "failed": failed}
