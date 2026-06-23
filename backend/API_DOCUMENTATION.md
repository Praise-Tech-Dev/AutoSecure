# AutoSecure API Documentation

**Version:** 1.0.0  
**Base URL:** `http://localhost:8000/api/`

## Interactive API Documentation

Access live API docs in your browser:

- **Swagger UI:** http://localhost:8000/api/docs/
- **ReDoc:** http://localhost:8000/api/redoc/
- **OpenAPI Schema (JSON):** http://localhost:8000/api/schema/

---

## Core Endpoints

### Cameras (`/api/cameras/`)

Register and manage surveillance camera feeds.

**GET** `/api/cameras/`

- List all cameras
- Query params: `is_active=true|false`, `search=Camera+Name`
- Response: Array of camera objects with `id`, `name`, `stream_source`, `is_active`, `created_at`

**POST** `/api/cameras/`

- Register a new camera
- Body: `{ "name": "Main Lab", "stream_source": "../datasets/lab.mp4", "is_active": true }`

**GET/PATCH/DELETE** `/api/cameras/{id}/`

- Retrieve, update, or delete a specific camera

---

### Alerts (`/api/alerts/`)

Real-time security alert management (main endpoint for frontend dashboard).

**GET** `/api/alerts/`

- List all alerts (newest first, paginated)
- Query params:
  - `status=New|Under Review|Resolved`
  - `camera={camera_id}`
  - `alert_type=loitering|restricted_entry|...`
  - `search=Person|notes_text`
  - `ordering=-timestamp|confidence_at_trigger`

**POST** `/api/alerts/`

- Create a new alert (usually done by run_perception.py)
- Body:
  ```json
  {
    "camera": 1,
    "alert_type": "loitering",
    "confidence_at_trigger": 0.95,
    "actor_class": "person",
    "bbox_trigger": "[100, 200, 300, 400]",
    "status": "New",
    "notes": "Suspicious behavior detected",
    "evaluation_tag": null
  }
  ```

**GET** `/api/alerts/{id}/`

- Retrieve full alert details including linked screenshot

**PATCH** `/api/alerts/{id}/`

- Update triage status or notes
- Body: `{ "status": "Under Review", "notes": "..." , "evaluation_tag": "Valid Threat" }`

**GET** `/api/alerts/{id}/screenshot/`

- Retrieve screenshot metadata for an alert
- Response: `{ "id": 123, "alert": UUID, "image_path": "media/screenshots/...", "captured_at": "..." }`

**POST** `/api/alerts/reset/`

- **TESTING ONLY:** Clear all alerts from database

---

### Detection Telemetry (`/api/detections/`)

High-frequency object detection logs (read-only, for analytics).

**GET** `/api/detections/`

- Query all detection frames
- Query params:
  - `camera={id}` — Filter by camera
  - `object_class=person|car|...` — Filter by detected class
  - `ordering=-timestamp|confidence` — Sort results

**GET** `/api/detections/{id}/`

- Retrieve a single detection frame with parsed bbox coordinates

---

### Alert Screenshots (`/api/screenshots/`)

Screenshot artifacts linked to alerts (read-only).

**GET** `/api/screenshots/`

- List all captured screenshots
- Query params: `alert={alert_id}`

**GET** `/api/screenshots/{id}/`

- Retrieve screenshot metadata and image path

---

## Frontend Integration Examples

### Fetch all active alerts

```javascript
fetch("http://localhost:8000/api/alerts/?status=New")
  .then((r) => r.json())
  .then((data) => console.log(data));
```

### Update alert triage

```javascript
fetch("http://localhost:8000/api/alerts/{alert_id}/", {
  method: "PATCH",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    status: "Under Review",
    evaluation_tag: "Valid Threat",
    notes: "Confirmed intrusion detected by security personnel",
  }),
});
```

### Fetch detection analytics for a camera

```javascript
fetch("http://localhost:8000/api/detections/?camera=1&ordering=-timestamp")
  .then((r) => r.json())
  .then((data) => {
    // Analyze detection trends, confidence distribution, etc.
    data.results.forEach((detection) => {
      console.log(
        `${detection.object_class}: ${detection.confidence.toFixed(2)}`,
      );
      console.log(detection.bbox_coordinates_parsed); // [x_min, y_min, x_max, y_max]
    });
  });
```

---

## Schema Fields

### Alert Object

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "camera": 1,
  "camera_name": "Main Lab Server Pod & Assets",
  "alert_type": "loitering",
  "timestamp": "2026-06-23T14:30:45.123456Z",
  "confidence_at_trigger": 0.95,
  "status": "New",
  "evaluation_tag": "Under Investigation",
  "notes": "Person loitering near restricted server area",
  "actor_class": "person",
  "bbox_trigger": "[100, 200, 300, 400]",
  "bbox_trigger_parsed": [100, 200, 300, 400],
  "screenshot": {
    "id": 5,
    "alert": "550e8400-...",
    "image_path": "media/screenshots/550e8400-....jpg",
    "captured_at": "2026-06-23T14:30:45.654321Z"
  }
}
```

### Camera Object

```json
{
  "id": 1,
  "name": "Main Lab Server Pod & Assets",
  "stream_source": "../datasets/laboratory_test.mp4",
  "is_active": true,
  "created_at": "2026-06-23T10:00:00.000000Z"
}
```

### DetectionLog Object

```json
{
  "id": 12345,
  "camera": 1,
  "object_class": "person",
  "confidence": 0.87,
  "bbox_coordinates": "[100, 200, 300, 400]",
  "bbox_coordinates_parsed": [100, 200, 300, 400],
  "timestamp": "2026-06-23T14:30:45.123456Z"
}
```

---

## Authentication & CORS

Currently **no authentication required** for development (all origins allowed).  
For production, configure:

- **CORS_ALLOWED_ORIGINS** in `settings.py`
- **Token authentication** or **JWT** (update as needed)

---

## Error Handling

All endpoints return standard HTTP status codes:

- `200 OK` — Success
- `201 Created` — Resource created
- `204 No Content` — Success with no response body
- `400 Bad Request` — Invalid input
- `404 Not Found` — Resource not found
- `500 Internal Server Error` — Server error

---

## Running the Server

```bash
cd backend
export DB_PASSWORD='your_postgres_password'  # Linux/Mac
# or on Windows PowerShell:
$env:DB_PASSWORD='your_postgres_password'

# Start the server
python manage.py runserver 0.0.0.0:8000
```

Then visit: **http://localhost:8000/api/docs/**

---

## Performance Notes

- Detection logs grow rapidly (high-frequency); use `?ordering=-timestamp&limit=100` to paginate
- Alerts are ordered newest-first by default
- All timestamps are in **UTC ISO-8601 format**
- Bbox coordinates are **[x_min, y_min, x_max, y_max]** pixel values

---

Generated for frontend integration on **2026-06-23**
