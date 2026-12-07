# Backend – Tourist Itinerary Management System

Python + FastAPI backend (application layer), following the agreed architecture in
[`docs/architecture.md`](../docs/architecture.md). The React frontend and the
PostgreSQL/PostGIS data layer are not part of this code yet.

## Sprint 1 - implemented user stories

| Story | Issue | Rules | REST endpoints | Tests |
|---|---|---|---|---|
| US01 - Create draft itinerary | #1 | `itinerary_system/us01_create_itinerary.py` | `itinerary_system/api/routes/us01_routes.py` | `tests/test_us01_*.py` |
| US02 - Add and edit geolocated fixed stops | #6 | `itinerary_system/us02_manage_stops.py` | `itinerary_system/api/routes/us02_routes.py` | `tests/test_us02_*.py` |
| US03 - Order fixed stops and calculate segments | #7 | `itinerary_system/us03_order_stops.py` | `itinerary_system/api/routes/us03_routes.py` | `tests/test_us03_*.py` |
| US04 - Publish itinerary | #8 | `itinerary_system/us04_publish_itinerary.py` | `itinerary_system/api/routes/us04_routes.py` | `tests/test_us04_*.py` |
| US05 - Browse published itineraries | #9 | `itinerary_system/us05_browse_itineraries.py` | `itinerary_system/api/routes/us05_routes.py` | `tests/test_us05_*.py` |

Shared building blocks: `models.py` (data), `errors.py`, `repository.py` (in-memory storage),
`permissions.py` (who may change an itinerary), `api/app.py`, `api/dependencies.py`, `api/schemas.py`.

## Install

Python 3.10 or newer. From the repository folder:

```bash
python -m pip install --upgrade -r backend/requirements.txt
```

## Run the tests (pytest + FastAPI TestClient)

```bash
python -m pytest backend -v
```

Only one story, for example US03:

```bash
python -m pytest backend/tests/test_us03_order_stops.py backend/tests/test_us03_api.py -v
```

Each test name starts with the acceptance condition it checks (`test_ac01_...`, `test_ac02_...`).
From inside the `backend` folder, `python -m pytest -v` works too.

## Run the API

```bash
python -m uvicorn itinerary_system.api.app:app --reload --app-dir backend
```

Open http://127.0.0.1:8000/docs to try every endpoint. Stop the server with `Ctrl+C`.

| Method | Path | Story |
|---|---|---|
| POST / GET | `/editor/itineraries` | US01 |
| GET | `/editor/itineraries/{id}` | US01 |
| POST / GET | `/editor/itineraries/{id}/stops` | US02 |
| PATCH | `/editor/itineraries/{id}/stops/{stop_id}` | US02 |
| GET | `/editor/itineraries/{id}/map` | US02 |
| PUT | `/editor/itineraries/{id}/stops/order` | US03 |
| GET | `/editor/itineraries/{id}/segments` | US03 |
| GET | `/editor/itineraries/{id}/publication-check` | US04 |
| POST | `/editor/itineraries/{id}/publish` | US04 |
| GET | `/catalog`, `/catalog/{id}`, `/catalog/{id}/map` | US05 |

### Authentication and Authorization (TECH-03 #4)

Authentication uses JWT access tokens and Argon2 password hashing.

#### Development account configuration

Before starting the backend, configure the following environment
variables in PowerShell using your own local development passwords:

```powershell
$env:ANNA_PASSWORD = "<local-password>"
$env:MARCO_PASSWORD = "<local-password>"
$env:OPERATOR_PASSWORD = "<local-password>"
$env:LISA_PASSWORD = "<local-password>"
```

Available development accounts:

| Username | User ID | Role |
|---|---|---|
| anna | ed-1 | Editor |
| marco | ed-2 | Editor |
| operator | op-1 | Operator |
| lisa | tu-1 | Tourist |

Accounts are created at startup when their corresponding password
environment variables are configured.

#### Login through Swagger

1. Start the backend and open http://127.0.0.1:8000/docs.
2. Execute `POST /auth/login` with your username and password.
3. Copy the returned access token.
4. Click Authorize and enter the token.
5. Access endpoints according to your assigned role.

For direct API requests, send the header:

`Authorization: Bearer <access_token>`

Access tokens expire after 30 minutes.
The previous `X-User-Id` authentication mechanism is no longer supported.

Public itinerary browsing does not require authentication.

#### HTTP error responses

- 401: Invalid login credentials or invalid/expired access token.
- 403: Missing authentication or insufficient permissions.
- 404: Resource not found.
- 409: Invalid resource status (e.g. already published).
- 422: Invalid data (`problems` lists validation issues for domain errors).

#### Security and current limitations

- Passwords are stored as Argon2 hashes.
- Credentials and signing keys must not be committed to GitHub.
- The JWT signing key can be configured through `JWT_SECRET_KEY`.
- If no signing key is configured, a random development key is generated.
- User accounts and itinerary data are currently stored in memory.
- Public registration and persistent account storage are not yet implemented.

## Run the demo (no server needed)

```bash
python backend/demo.py
```

Shows the Sprint 1 flow in the terminal and creates `itinerary_map.html` with the stops on a map.

## Known limitations (Sprint 1)

- Authentication and role-based authorization are implemented through TECH-03 using JWT access tokens and Argon2 password hashing.
- Development accounts are initialized using environment variables.
- User accounts are stored in memory. Persistent account storage and public registration are not implemented yet.
- Data is kept in memory (`ItineraryRepository`); PostgreSQL/PostGIS can replace it later
  without changing the user-story rules.
- Only the responsible editor (the creator) can change an itinerary, and only while it is a Draft.
- New stops are added at the end; a new order must list every stop of the itinerary exactly once.
- Segment distances are straight-line distances (haversine), not road distances.
- Maximum lengths: title 120, theme 60, geographic area 120, description 2000 characters;
  stop name 120 characters.
- The catalog is sorted by title; the short description is cut from the description (max 120 characters).
