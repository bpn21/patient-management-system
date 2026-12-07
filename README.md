# Patient Management System — Backend

---

## Live Links

- **Live Frontend:** https://pms.recordinvoice.com
- **Live Backend & Swagger UI:** https://patient-management-backend-main.onrender.com
- **Frontend Repository:** https://github.com/bipingaire/patient-management-frontend
- **Backend Repository:** https://github.com/bipingaire/patient-management-system

---

## Environment Variables

- It is important to locate the `.env` in the same directory where you run the command (where the `compose.yml` is located).
- Copy `.env.example` to `.env` in the repository root before running locally.

---

## Build & Run with Docker

- Docker build uses `python:3.11-slim` as base image having size `~200MB` (light image).
- Build stage and run stage is maintained in same Dockerfile.

### Start the Application

Run the following command:

```bash
cp .env.example .env
docker compose up --build
```

- Starts PostgreSQL (`postgres:16-alpine`) and the Flask API (`http://localhost:5000`).
- `entrypoint.sh` automatically runs `flask --app run.py db upgrade` on startup before launching the server.
- Interactive **Swagger UI** is available at `http://localhost:5000/`.

### Access the Running Container

To get inside the container:

```bash
docker exec -it patient_mgmt /bin/sh   # or /bin/bash
```

- `exec`: execute
- `-it`: interactive terminal
- `patient_mgmt`: the backend container defined in `compose.yml` file
- `sh/bash`: Shell

---

## Production Deployment & CI/CD

### Production Server

- **Gunicorn** server is used for production deployment.

### CI/CD Backend

In order to deploy the backend application, GitHub Actions is used:

- Uses GitHub Action `docker/metadata-action@v3` to extract metadata from `Dockerfile`.
- Logs in to Docker registry using GitHub Action `docker/login-action@v1`.
- Uses `docker/build-push-action@v2` to build and push the image `"bpng21/patient-management-backend"` to Docker Hub.
- Secrets are defined at repository level under **Settings -> Actions -> Secrets**.
- `"bpng21/patient-management-backend"` image is linked with Render.
- Webhook is setup for Render to pull the latest built image by running:
  ```bash
  curl -f -X POST "${{ RENDER_DEPLOY_HOOK_URL }}"
  ```

---

## Frontend Shared State Choice

Frontend uses **Angular Signals** (`signal()` and `computed()`) inside the root-provided `PatientService` to share patitent status count at nav bar. 
As Signals offer simpler syntax, automatic dependency tracking, 
---

## Frontend Components

Custom reusable Angular components:

### `app-ng-btn`

Inputs accepted by `app-ng-btn`:

| Input | Type | Default |
| :--- | :--- | :--- |
| `label` | `string` | `''` |
| `color` | `string` | `'btn-primary'` |
| `size` | `string` | `''` |
| `outline` | `boolean` | `false` |
| `rounded` | `boolean` | `false` |
| `disabled` | `boolean` | `false` |
| `type` | `string` | `'button'` |
| `icon` | `string` | `''` |
| `customClass` | `string` | `''` |
| `loading` | `boolean` | `false` |

### `app-ng-table`

Signal inputs and outputs accepted by `app-ng-table`:
Table action (view, edit and delete) is controlled by **Context** (Context Propagation).


| Property | Kind | Type | Default |
| :--- | :--- | :--- | :--- |
| `rows` | `input` | `any[]` | `[]` |
| `columns` | `input` | `NgTableColumn[]` | `[]` |
| `grid` | `input` | `boolean` | `false` |
| `pagination` | `input` | `NgTablePagination` | `{ has_next: false, has_prev: false }` |
| `next` | `output` | `void` | — |
| `prev` | `output` | `void` | — |

---

## Frontend CICD
I have  deployed application to **Render**. which automtically builds the latest **pushes**.
There is no any reverse proxy, directly accessing the application through Render.




## Assumptions, Additions & Notes

### API Documentation

- Interactive **OpenAPI / Swagger** docs are served directly at `/` (`http://localhost:5000/` and https://patient-management-backend-main.onrender.com/).

### Datetime Contract

- The frontend converts `<input type="datetime-local">` values to UTC ISO 8601 (`Z`).
- Backend replaces the timezone info with UTC and stores it as a naive datetime.
- When frontend makes an API call, it gets UTC as naive. Frontend adds `"Z"` and converts to local time before displaying.

### Additions Beyond Spec

- Server-side **cursor pagination** and search (`GET /patients?search=&cursor=&limit=&direction=next|prev`).
- Live deployment on **Render** + **Neon** serverless PostgreSQL (with `pool_pre_ping=True` and `pool_recycle=300`) and GitHub Actions CI/CD to Docker Hub.
- DB pooling every `300` seconds makes the connection alive at production.
- Neon will close the connection if there is no activity for more than 10 minutes.

---

In Addition to the Spec file, here are some API examples (`curl`):

## Live API Examples (`curl`)

```bash
# GET all patients (with optional cursor pagination & search)
curl https://patient-management-backend-main.onrender.com/patients
curl https://patient-management-backend-main.onrender.com/patients?limit=5&search=jane"

# GET one patient by ID
curl https://patient-management-backend-main.onrender.com/patients/1

# POST create a patient
curl -X POST https://patient-management-backend-main.onrender.com/patients \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Jane Doe",
    "age": 42,
    "notes": "Urgent follow-up",
    "check_datetime": "2026-11-10T09:30:00Z",
    "blood_group": "AB+"
  }'

# PUT full replace an existing patient
curl -X PUT https://patient-management-backend-main.onrender.com/patients/1 \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Jane Doe",
    "age": 43,
    "notes": "Routine check",
    "check_datetime": "2026-11-10T09:30:00Z",
    "blood_group": "AB+"
  }'

# DELETE a patient
curl -X DELETE https://patient-management-backend-main.onrender.com/patients/1

# POST batch upsert (create & update)
curl -X POST https://patient-management-backend-main.onrender.com/patients/upsert-batch \
  -H "Content-Type: application/json" \
  -d '[
    { "name": "John Smith", "age": 35, "check_datetime": "2026-11-10T09:30:00Z", "blood_group": "O+" },
    { "id": 1, "name": "Jane Updated", "age": 44, "notes": "Urgent", "check_datetime": "2026-11-10T09:30:00Z" }
  ]'
```
