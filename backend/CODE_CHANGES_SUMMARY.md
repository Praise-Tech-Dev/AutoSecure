Project: AutoSecure — Code Changes and Implementation Summary

Purpose

- Provide a concise, research-ready record of all code changes made during development of the AutoSecure backend.
- Useful for inclusion in research documentation, project reports, or reproducibility notes.

High-level objectives

- Migrate from SQLite to PostgreSQL and handle credentials securely.
- Implement a full REST API for surveillance/security operations (authentication, alerts, incidents, video uploads, camera control, dashboard analytics).
- Add Swagger/OpenAPI documentation endpoints via drf-spectacular.
- Introduce environment variable management with a `.env` file and `python-dotenv`.

Repository structure (relevant folders)

- `backend/` — Django project root (manage.py, settings, apps).
- `accounts/` — Custom user model and authentication views.
- `alerts/` — Core models (Alert, Camera, DetectionLog, AlertScreenshot, UploadedVideo), serializers, viewsets, and API endpoints.
- `dashboard/` — Analytics endpoint providing summaries for the frontend dashboard.
- `incidents/` — Incident model linked to alerts, incidents CRUD API.
- `datasets/` — Utilities for downloading test assets.

Summary of code changes and why

1. Database migration and secure credentials

- Moved from SQLite to PostgreSQL using environment variables for credentials.
- Added `.env` file (not committed) to store `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, and other secrets.
- Integrated `python-dotenv` in `backend/settings.py` to call `load_dotenv()` and read `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` from environment.
- Reason: Keep secrets out of source control and make deployment configuration flexible.

2. `accounts` app enhancements

- Implemented a custom `User` model extending `AbstractUser` with a `role` field (roles: `ROLE_ADMIN`, `ROLE_SECURITY`).
- Added authentication endpoint (`/api/login/`) using `rest_framework.authtoken`. The login view returns token and user info `{id, username, role}`.
- Reason: Role-based access control required by the frontend and endpoints.

3. `alerts` app: models, serializers, and viewsets

- Models:
  - `Alert`: primary model for detections; uses UUID primary key and a `ForeignKey` to `Camera` (previously mis-modeled as an integer). Adjusted to support DB-level relations and DRF filtering.
  - `Camera`: stores camera metadata.
  - `DetectionLog`: stores raw detection entries.
  - `AlertScreenshot`: OneToOne relation to `Alert` with stored screenshot file.
  - `UploadedVideo`: newly added model to persist uploaded video files.
- Serializers:
  - `AlertSerializer` updated to include `SerializerMethodField`s for computed fields such as `camera_name`, `screenshot_url`, and parsed bounding-box triggers. Fixed earlier bug where `screenshot_url` was declared in `Meta.fields` but not defined.
- Views / API:
  - `AlertViewSet` with filtering, list/retrieve endpoints, and proper serializer responses.
  - Standalone endpoints for uploading videos (`upload_video`), and camera control (`start_camera`, `stop_camera`).
- Reason: Provide robust API access to alerts, attachments, and camera operations for the frontend and downstream processing.

4. `incidents` app

- Added `Incident` model with UUID primary key, severity level choices (Low/Medium/High), and `ManyToManyField` to `alerts.Alert` as `associated_alerts`.
- Implemented basic serializer and views for CRUD operations on incidents.
- Reason: Track cases that collect multiple alerts into an incident record for incident response workflows.

5. `dashboard` app

- Added `DashboardSummaryView` endpoint to compute metrics such as `alerts_today`, `pending_review`, `false_alarm_rate`, and `active_cameras`.
- Used ORM queries (e.g., `Alert.objects.filter(timestamp__date=today)`) to produce analytics for the frontend dashboard.

6. API endpoints and documentation

- Ensured DRF configuration and routing in `backend/urls.py` to expose endpoints including `/api/schema/` and `/api/docs/` via `drf-spectacular`.
- Implemented the complete set of REST endpoints required by the project (authentication, alerts CRUD, incidents CRUD, uploads, camera controls, dashboard summary).

7. Migrations and data model fixes

- Created migrations to reflect model changes:
  - Converted integer camera reference to `ForeignKey` (fixed filter/schema errors).
  - Added `UploadedVideo` model and generated migration.
- Reason: Keep Django schema consistent with models and DRF schema generator.

8. Security and best-practice updates

- Added `.env` to `.gitignore` and confirmed `manage.py check` passes after `load_dotenv()` integration.
- Read `SECRET_KEY` from env var; provided a secure fallback for development only.
- `DEBUG` now toggles based on env variable (string parsing into boolean).
- `ALLOWED_HOSTS` derived from a comma-separated env var.

Testing and verification

- Ran `manage.py check` to validate Django settings after changes. No system check issues reported.
- Verified `drf-spectacular` schema generation works after fixing model relationships and serializer issues.

How to reproduce the environment (high-level)

1. Create a Python virtual environment and install requirements (project's requirements file expected).
2. Create a `.env` file at `backend/.env` with:
   - `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
   - `SECRET_KEY` (or rely on fallback for development)
   - `DEBUG=True` or `False`
   - `ALLOWED_HOSTS=127.0.0.1,localhost`
3. Run database migrations: `python manage.py migrate`.
4. Create a superuser: `python manage.py createsuperuser`.
5. Run server: `python manage.py runserver`.

Files changed (high level)

- `backend/backend/settings.py` — load_dotenv integration; env-based secrets
- `backend/accounts/models.py` — custom user model with `role`
- `backend/accounts/views.py` — login endpoint returning auth token
- `backend/alerts/models.py` — Alert, Camera, DetectionLog, AlertScreenshot, UploadedVideo
- `backend/alerts/serializers.py` — fixed `screenshot_url` SerializerMethodField and other computed fields
- `backend/alerts/views.py` — ViewSet and video/camera endpoints
- `backend/dashboard/views.py` — dashboard summary endpoint
- `backend/incidents/models.py` — Incident model and relations
- `backend/.env` — environment variable storage (not committed to VCS)
- migrations: created several migration files to align DB with models

Limitations & notes for the research write-up

- The `.env` file contains real credentials; do NOT include it in publications or version control.
- The `SECRET_KEY` fallback is intended for local development only.
- Some endpoints that interact with physical cameras (`start_camera`, `stop_camera`) are implemented as API hooks — hardware integration testing is needed for production.
- Performance and scaling considerations (e.g., using object storage for media, background processing for video analysis) are outside the scope of the current code changes but recommended for production.

Contact / Next steps

- If you want, I can generate a short diagram of the app architecture and API route list, or export the OpenAPI schema YAML/JSON for inclusion in your research appendix.

End of summary.
