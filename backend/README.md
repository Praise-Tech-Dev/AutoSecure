AutoSecure — Backend README

Overview
AutoSecure is a Django-based backend for a surveillance/security system. It provides REST APIs for authentication, alerts, incidents, video uploads, camera control, and a dashboard summary used by the frontend.

Quick start (development)

1. Create a virtual environment and activate it:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1   # PowerShell
# or
venv\Scripts\activate.bat    # cmd
```

2. Install dependencies (replace with your requirements file if available):

```powershell
pip install -r requirements.txt
```

3. Create a `.env` file in the `backend/` folder with the following keys:

```
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
```

Note: `.env` is ignored by `.gitignore`. Keep secrets out of source control.

4. Apply migrations and create a superuser:

```powershell
python manage.py migrate
python manage.py createsuperuser
```

5. Run the development server:

```powershell
python manage.py runserver
```

6. API docs and schema

- OpenAPI schema: `http://127.0.0.1:8000/api/schema/`
- Swagger UI: `http://127.0.0.1:8000/api/docs/`

Key endpoints (examples)

- `POST /api/login/` — user authentication; returns token and user info
- `GET /api/alerts/` — list alerts (filters available)
- `POST /api/alerts/upload_video/` — upload a video file
- `POST /api/camera/start/` — start camera by id
- `POST /api/camera/stop/` — stop camera by id
- `GET /api/dashboard/summary/` — summary metrics for the dashboard
- `CRUD /api/incidents/` — create/list/update/delete incidents

Testing & validation

- Run `python manage.py check` to validate Django configuration after changes.
- DRF/Spectacular schema generation verified after model relational fixes.

Notes for deployment

- For production, set `DEBUG=False` and provide a strong `SECRET_KEY` via environment variables (do not use `.env` with secrets in a public repo).
- Use a managed PostgreSQL database and configure `DB_HOST`/`DB_USER`/`DB_PASSWORD` accordingly.
- Serve static/media files with a dedicated storage (e.g., AWS S3) and configure `MEDIA_URL` and `MEDIA_ROOT`.
- Consider running long-running video processing tasks in background workers (Celery/RQ) and protect camera control endpoints.

Contributing / Research reproducibility

- The file `CODE_CHANGES_SUMMARY.md` contains a narrative summary of all code changes and rationale, suitable for inclusion in research appendices.

If you want, I can also:

- Export the OpenAPI schema (YAML/JSON) and include it in this repository.
- Produce a simple architecture diagram (Mermaid) showing app relationships.
