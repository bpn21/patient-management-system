from flask import request
from flask_restx import Namespace, Resource, fields
from app.models.patient import BloodGroup, PatientStatus
from app.services import patient_service


ns = Namespace("patients", description="Patient management operations")
blood_group_values = [bg.value for bg in BloodGroup]
status_values = [s.value for s in PatientStatus]

patient_input_model = ns.model(
    "PatientInput",
    {
        "name": fields.String(
            required=True, description="Patient full name", example="Jane Doe"
        ),
        "age": fields.Integer(required=True, description="Patient age", example=42),
        "notes": fields.String(
            required=False,
            allow_null=True,
            description="Optional notes",
            example="Urgent follow-up",
        ),
        "check_datetime": fields.String(
            required=True,
            description="ISO 8601 datetime",
            example="2026-11-10T09:30:00",
        ),
        "blood_group": fields.String(
            required=False,
            allow_null=True,
            enum=blood_group_values,
            description="Blood group",
            example="AB+",
        ),
    },
)

patient_output_model = ns.inherit(
    "Patient",
    patient_input_model,
    {
        "id": fields.Integer(readonly=True, description="Patient ID", example=12),
        "status": fields.String(readonly=True, enum=status_values, example="Checked"),
        "created_at": fields.String(readonly=True, example="2026-11-10T09:31:12"),
        "updated_at": fields.String(readonly=True, example="2026-11-10T09:31:12"),
    },
)

batch_item_model = ns.inherit(
    "PatientBatchItem",
    patient_input_model,
    {
        "id": fields.Integer(
            required=False, description="Omit to create; include to update"
        ),
    },
)

batch_failed_item_model = ns.model(
    "BatchFailedItem",
    {
        "item": fields.Raw(description="Original input item"),
        "reason": fields.String(description="Validation or lookup error message"),
    },
)

batch_result_model = ns.model(
    "UpsertBatchResult",
    {
        "success": fields.List(fields.Nested(patient_output_model)),
        "failed": fields.List(fields.Nested(batch_failed_item_model)),
    },
)


@ns.route("")
class PatientListResource(Resource):
    @ns.param("search", "Optional search text")
    @ns.param("cursor", "Optional cursor for pagination")
    @ns.param("per_page", "Optional page size")
    @ns.param("direction", "Pagination direction: 'next' or 'prev'")
    def get(self):
        search = request.args.get("search")
        direction = request.args.get("direction", "next")
        cursor_raw = request.args.get("cursor")
        per_page_raw = request.args.get("per_page")

        try:
            cursor = int(cursor_raw) if cursor_raw not in (None, "") else None
            per_page = int(per_page_raw) if per_page_raw not in (None, "") else 5
        except ValueError:
            ns.abort(400, "cursor and per_page must be integers")

        result = patient_service.get_cursor_patients(
            search=search,
            cursor=cursor,
            per_page=per_page,
            direction=direction,
        )
        return result, 200

    @ns.expect(patient_input_model, validate=False)
    @ns.response(201, "Patient created", patient_output_model)
    @ns.response(400, "Validation error")
    def post(self):
        try:
            patient = patient_service.create_patient(request.get_json(silent=True))
            return patient.to_dict(), 201
        except ValueError as e:
            ns.abort(400, str(e))


@ns.route("/<int:patient_id>")
@ns.param("patient_id", "The patient ID")
class PatientResource(Resource):
    @ns.marshal_with(patient_output_model)
    @ns.response(404, "Patient not found")
    def get(self, patient_id):
        patient = patient_service.get_patient_by_id(patient_id)
        if not patient:
            ns.abort(404, "Patient not found")
        return patient.to_dict(), 200

    @ns.expect(patient_input_model, validate=False)
    @ns.response(200, "Patient updated", patient_output_model)
    @ns.response(400, "Validation error")
    @ns.response(404, "Patient not found")
    def put(self, patient_id):
        patient = patient_service.get_patient_by_id(patient_id)
        if not patient:
            ns.abort(404, "Patient not found")
        try:
            updated = patient_service.update_patient(
                patient, request.get_json(silent=True)
            )
            return updated.to_dict(), 200
        except ValueError as e:
            ns.abort(400, str(e))

    @ns.response(204, "Patient deleted")
    @ns.response(404, "Patient not found")
    def delete(self, patient_id):
        patient = patient_service.get_patient_by_id(patient_id)
        if not patient:
            ns.abort(404, "Patient not found")
        patient_service.delete_patient(patient)
        return "", 204


@ns.route("/upsert-batch")
class PatientBatchResource(Resource):
    @ns.expect([batch_item_model], validate=False)
    @ns.marshal_with(batch_result_model)
    @ns.response(400, "Request body must be a JSON list")
    def post(self):
        try:
            result = patient_service.batch_upsert_patients(
                request.get_json(silent=True)
            )
            return result, 200
        except ValueError as e:
            ns.abort(400, str(e))
