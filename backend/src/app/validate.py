class ValidationError(ValueError):
    def __init__(self, message: str, errors: dict[str, str] | None = None):
        super().__init__(message)
        self.errors = errors or {}


def validate_payload(data, allow_id: bool):
    if not isinstance(data, dict):
        raise ValidationError("Payload must be a JSON object.")

    errors: dict[str, str] = {}

    if not allow_id and "id" in data:
        errors["id"] = "Client-supplied 'id' is not allowed."

    if "name" not in data or data["name"] is None:
        errors["name"] = "Missing required field: name"
    elif not isinstance(data["name"], str):
        errors["name"] = "'name' must be a string."
    elif len(data["name"]) > 100:
        errors["name"] = "'name' must not exceed 100 characters."

    if "age" not in data or data["age"] is None:
        errors["age"] = "Missing required field: age"
    elif not isinstance(data["age"], int) or isinstance(data["age"], bool):
        errors["age"] = "'age' must be an integer."

    notes = data.get("notes")
    if notes is not None and not isinstance(notes, str):
        errors["notes"] = "'notes' must be a string."

    blood_group = data.get("blood_group")
    blood_group_enum = None
    if blood_group is not None:
        if not isinstance(blood_group, str) or blood_group not in ALLOWED_BLOOD_GROUPS:
            errors["blood_group"] = (
                f"Invalid blood_group. Allowed: {', '.join(ALLOWED_BLOOD_GROUPS)}"
            )
        else:
            blood_group_enum = BloodGroup(blood_group)

    check_dt = None
    if "check_datetime" not in data or data["check_datetime"] is None:
        errors["check_datetime"] = "Missing required field: check_datetime"
    else:
        try:
            check_dt = parse_iso_utc(data["check_datetime"])
        except ValueError:
            errors["check_datetime"] = (
                "'check_datetime' must be a valid ISO 8601 datetime."
            )

    if errors:
        raise ValidationError("; ".join(errors.values()), errors=errors)

    prepared = {
        "name": data["name"],
        "age": data["age"],
        "blood_group": blood_group_enum,
        "notes": notes,
        "check_datetime": check_dt,
    }
    prepared["status"] = PatientStatus(evaluate_patient_status(prepared))
    return prepared
