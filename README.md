# UAP PlayDeck

**Campus Sports & Indoor Recreation Facility Reservation System**  
*University of Asia Pacific (UAP) — Dhaka, Bangladesh*

UAP PlayDeck is a full-stack web application built with **Django** and **vanilla ES6+ JavaScript** that manages hourly facility reservations across UAP's outdoor courts and indoor game zones. Designed for high concurrency and zero double-bookings, it enforces scheduling policies atomically at both the application and relational database layers.

---

## Key Features

- **Multi-Facility & Shared-Court Scheduling**: Supports outdoor multi-sport courts (**Futsal**, **Basketball**, **Badminton**) alongside indoor stations (**Table Tennis**, **Carrom**, **Chess**, **PlayStation 5**). Bookings on any shared-court sport automatically block overlapping slots across sibling sports.
- **Transactional Concurrency Control**: Prevents race conditions and double-bookings using atomic database transactions (`transaction.atomic()`), row-level locking (`select_for_update()`), and a conditional database `UniqueConstraint` on active `(resource, date, hour)` tuples.
- **Policy-Driven Booking Engine**:
  - Enforces academic-week operating hours (`09:00–17:00`, `Asia/Dhaka` timezone) with automatic Friday/Saturday closures.
  - Validates consecutive time-slot selection and caps reservations at **2 hours per student per day**.
  - Prevents retroactive bookings on elapsed hours and supports self-service cancellations for upcoming slots.
- **Role-Based Access & Dual Admin Interfaces**:
  - **Student Portal**: Self-service registration (validated against UAP's 8-digit student ID format), session-based authentication, live slot availability grid, and personal booking history.
  - **Operations Dashboard & Django Admin**: Real-time booking inspection, status filtering, one-click **CSV report export** (`/api/admin/export.csv`), and full model administration via `/django-admin/`.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.11+, Django 5.x / 6.x |
| **Database** | SQLite (Development) / PostgreSQL-ready ORM schema |
| **Frontend** | HTML5, CSS3 (Custom Properties & Responsive Grid), Vanilla JavaScript (Fetch API + CSRF) |
| **Authentication & Security** | Django Auth (`PBKDF2` password hashing), HttpOnly Session Cookies, CSRF Middleware |
| **Testing & CLI** | `django.test.TestCase`, Custom `manage.py` Management Commands |

---

## Architecture & Project Structure

```text
uap-playdeck-django/
├── manage.py
├── requirements.txt
├── uap_playdeck/                  # Project configuration package
│   ├── settings.py                # Timezone (Asia/Dhaka), static files, security & DB settings
│   ├── urls.py                    # Root URL router & Django Admin mount
│   ├── asgi.py
│   └── wsgi.py
└── playdeck/                      # Core domain application
    ├── models.py                  # StudentProfile & Booking models + partial UniqueConstraint
    ├── views.py                   # REST-style JSON API endpoints & atomic booking engine
    ├── urls.py                    # App-level API & template routes
    ├── admin.py                   # Django Admin registrations & list filters
    ├── tests.py                   # Integration tests (auth, concurrency rules, shared courts)
    ├── migrations/
    │   └── 0001_initial.py
    ├── management/commands/
    │   └── seed_playdeck.py       # Idempotent database seeder for admin & demo data
    ├── templates/playdeck/
    │   └── index.html             # Server-rendered SPA shell with Django static tags
    └── static/playdeck/
        ├── css/style.css
        ├── js/app.js
        └── img/                   # Facility & brand media assets
```

---

## API Overview

All mutating endpoints enforce CSRF token validation (`X-CSRFToken`) and return structured JSON responses.

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Renders the main application shell |
| `GET` | `/api/bootstrap/` | Public | Returns current session user, operating rules, and facility metadata |
| `GET` | `/api/availability/` | Public | Queries booked/blocked hours for a given facility and ISO date |
| `POST` | `/api/auth/signup/` | Public | Registers a new student account (`8-digit ID`, department, mobile, password) |
| `POST` | `/api/auth/login/` | Public | Authenticates student or staff credentials and establishes a session |
| `POST` | `/api/auth/logout/` | Authenticated | Terminates the active user session |
| `GET` | `/api/bookings/` | Authenticated | Lists upcoming and historical reservations for the logged-in student |
| `POST` | `/api/bookings/create/` | Authenticated | Atomically validates and creates consecutive 1-hour slot reservations |
| `POST` | `/api/bookings/<id>/cancel/` | Authenticated | Cancels an active upcoming reservation owned by the requesting student |
| `GET` | `/api/admin/data/` | Staff / Admin | Fetches aggregated booking records and facility utilization metrics |
| `GET` | `/api/admin/export.csv` | Staff / Admin | Streams a downloadable CSV audit log of all facility reservations |

---

## Local Development Setup

### 1. Clone & Create a Virtual Environment

```bash
git clone <your-repository-url>
cd uap-playdeck-django

python -m venv venv
source venv/bin/activate        # Windows (CMD/PowerShell): venv\Scripts\activate
```

### 2. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Initialize the Database & Seed Data

```bash
python manage.py migrate
python manage.py seed_playdeck --with-demo
```

### 4. Run the Development Server

```bash
python manage.py runserver
```

Navigate to `http://127.0.0.1:8000/` in your browser.

---

## Running the Test Suite

Execute the automated test suite covering user registration, slot validation, shared-court conflict detection, and cancellation workflows:

```bash
python manage.py test playdeck
```

---

## Environment Variables & Default Credentials

For production deployments, configure the following environment variables rather than relying on development defaults:

| Variable | Purpose | Default (Development) |
| :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | Cryptographic signing key | Built-in dev fallback key |
| `DJANGO_DEBUG` | Enables/disables debug mode (`True`/`False`) | `True` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated permitted hostnames | `127.0.0.1,localhost` |
| `PLAYDECK_ADMIN_USER` | Default staff/admin username | `admin` |
| `PLAYDECK_ADMIN_PASS` | Default staff/admin password | `uap-admin` |

### Seeded Development Accounts

- **Admin Panel (`/django-admin/` & In-App Admin Modal)**: `admin` / `uap-admin`
- **Demo Student Account** *(created when running `--with-demo`)*: Registration No. `22101045` / Password `demo1234`

---

## License

Developed for the University of Asia Pacific (UAP) campus community.