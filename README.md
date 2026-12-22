# Case Management System

[![CI](https://github.com/Yashvardhan-dev-exe/case-management-system/actions/workflows/ci.yml/badge.svg)](https://github.com/Yashvardhan-dev-exe/case-management-system/actions/workflows/ci.yml)

A full-stack web application for centralized client case records, ABA workflow tracking, employee management, dashboard analytics, and reporting — with role-based access enforced on the backend.

> **Demo data warning:** This project handles sensitive case information. Use only fictional demo records for screenshots, demos, and portfolio use. Never commit real client records, databases, uploaded files, or secrets to version control.

## Features

- **Authentication and roles** — session login for employee accounts and Django administrator accounts; Administrator (full access) and Viewer (read-only) roles enforced by Django REST Framework permissions, not only by the UI.
- **Dashboard** — KPI cards (total clients, active cases, pending intake, therapy started), case-status donut chart, insurance distribution bars, priority queue, upcoming expected starts, recent cases, recent activity, and attention items.
- **Clients** — search and filters (priority, insurance, status, stage), add/edit through a popup form with grouped sections and inline validation, client detail view, delete confirmation.
- **ABA workflow** — a 27-step intake workflow per client (inquiry through therapy start), grouped into collapsible phases, with status/date/notes editing, completed-step timeline showing who updated each step and when, and automatic progress calculation. PCP-signature steps apply only where required.
- **Cases** — case queue with case ID, assignee, priority, current workflow stage, progress, and expected start date, with search/filter/sort.
- **BCBA / Doctors** — administrator-managed BCBA list used by the BCBA workflow steps (4, 8, 16, 18, 20) and the Assigned BCBA dropdown.
- **Employees** — administrator-managed employee accounts with Administrator/Viewer roles and active/inactive status. Passwords are write-only and hashes are never returned by the API.
- **Reports** — administrator-only analytics with priority/insurance/status and date filters, workflow-completion statistics, employee workload chart, CSV/Excel-compatible export, and print/PDF view.
- **Settings** — profile view, change password, and device-local notification preferences.
- **Priority scoring** — configurable scoring from diagnosis, insurance response, communication rating, urgency, waiting days, expected therapy hours, location availability, and age, producing Critical/High/Medium/Low levels. These are application categorization rules, not medical diagnoses.

## Screenshots

<!-- TODO: add screenshots using fictional demo data only (never real client records). -->

_Screenshots coming soon — fictional demo data only:_

- Login page
- Dashboard with charts
- Clients list and Add Client popup
- Client detail with ABA workflow timeline
- Reports page

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django 6, Django REST Framework |
| Frontend | React 19, Vite |
| Database | SQLite (local/demo) |
| Charts | Inline SVG charts (no chart library) |
| Styling | Custom CSS design system (Navy `#14213D`, Teal `#14B8A6`, Inter) |
| Auth | Django session authentication with CSRF protection |

The React frontend uses internal page-state navigation, a small fetch-based API service, and inline SVG icons/charts. React Router, Axios, Recharts, and icon libraries are intentionally not required.

## Architecture

```text
React (Vite, port 5173)
        |  fetch /api/* (Vite proxy in development)
        v
Django REST Framework API (port 8000)
        |
        +-- accounts   employee accounts and roles
        +-- clients    client records, doctors, ABA workflow
        +-- dashboard  dashboard statistics
        +-- reports    report filters and CSV export
        +-- api        REST endpoints, serializers, permissions
        |
        v
SQLite database
```

Legacy Django template pages remain available alongside the React frontend; both use the same models and database.

## Project Structure

```text
case-management-system/
|-- accounts/            Employee accounts, roles, legacy login pages
|-- api/                 REST API: views, serializers, permissions, tests
|-- clients/             Client, Doctor, ABA workflow models and pages
|-- config/              Django settings and root URLs
|-- dashboard/           Dashboard statistics
|-- docs/                Production checklist
|-- frontend/
|   |-- src/
|   |   |-- components/  Sidebar, Navbar, StatCard, DataTable, charts, badges
|   |   |-- layouts/     Dashboard layout
|   |   |-- pages/       Login, Dashboard, Clients, Cases, Reports,
|   |   |                Employees, Doctors, Settings
|   |   |-- services/    API client and form validation
|   |   |-- styles/      Global design system CSS
|   |   |-- App.jsx      App state and page composition
|   |-- package.json
|   |-- vite.config.js   Dev proxy: /api -> http://127.0.0.1:8000
|-- reports/             Reports and CSV export
|-- templates/           Legacy Django templates
|-- .env.example         Environment variable template (no real secrets)
|-- requirements.txt
|-- manage.py
```

## Local Setup

### Prerequisites

- Python 3.12+ (developed with Python 3.14)
- Node.js 20+ and npm

### Backend

```powershell
cd case-management-system
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set a real local secret key (generate one with `python -c "import secrets; print(secrets.token_urlsafe(50))"`). Never commit `.env`.

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Backend runs at `http://127.0.0.1:8000/`.

### Frontend

In a second terminal:

```powershell
cd case-management-system\frontend
npm install
npm run dev
```

Open `http://localhost:5173/` and log in with the superuser account, or with an employee account created from the Employees page. Both servers must be running; the Vite dev server proxies `/api` requests to Django on port 8000.

### Production build check

```powershell
cd frontend
npm run build
```

## Environment Variables

| Variable | Local | Production |
|---|---|---|
| `DJANGO_SECRET_KEY` | Your local secret | Long random secret from the host's secret store |
| `DJANGO_DEBUG` | `true` | `false` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Your domain(s), comma-separated |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | _(empty; Vite origins built in)_ | `https://your-domain` |
| `DJANGO_SECURE_SSL` | `false` | `true` only behind real HTTPS |

`DJANGO_SECURE_SSL=true` enables SSL redirect, secure session/CSRF cookies, and HSTS. Keep it `false` for local HTTP development or login cookies will break.

## API Summary

All endpoints are under `/api/`. Protected endpoints require a logged-in session.

| Endpoint | Methods | Access |
|---|---|---|
| `/api/health/` | GET | Public |
| `/api/auth/csrf/` | GET | Public (sets CSRF cookie) |
| `/api/auth/login/` | POST | Public |
| `/api/auth/me/` | GET | Logged in |
| `/api/auth/logout/` | POST | Logged in |
| `/api/auth/change-password/` | POST | Logged in (own account) |
| `/api/dashboard/` | GET | Administrator, Viewer |
| `/api/clients/` | GET, POST | Read: both roles. Create: Administrator |
| `/api/clients/<id>/` | GET, PUT, PATCH, DELETE | Read: both roles. Write: Administrator |
| `/api/clients/<id>/workflow/` | GET | Administrator, Viewer |
| `/api/clients/<id>/workflow/<step_id>/` | PUT, PATCH | Administrator |
| `/api/doctors/` and `/api/doctors/<id>/` | GET, POST, PUT, PATCH, DELETE | Administrator |
| `/api/employees/` and `/api/employees/<id>/` | GET, POST, PUT, PATCH, DELETE | Administrator |
| `/api/reports/` | GET | Administrator |
| `/api/reports/csv/` | GET | Administrator |

## Roles and Security

| Capability | Administrator | Viewer |
|---|---|---|
| View dashboard, clients, cases, workflow | Yes | Yes |
| Add/edit/delete clients, update workflow | Yes | No |
| BCBA/doctors, employees, reports | Yes | No |
| See Admin Notes | Yes | No — omitted by the backend API |
| Change own password | Yes | Yes |

Security measures in place:

- Backend-enforced permissions on every API endpoint.
- Admin Notes are removed from Viewer API responses on the server, not merely hidden in React.
- Client list and dashboard payloads exclude phone, email, member ID, and notes.
- Passwords are hashed; employee password hashes are never returned by the API.
- CSRF protection on all write requests; session cookies are HttpOnly with SameSite=Lax.
- Secret key and deployment settings come from environment variables; `.env`, databases, media uploads, virtual environments, and build output are git-ignored.
- Security headers: content-type nosniff, frame denial, same-origin referrer policy; HSTS and secure cookies when HTTPS is enabled.

This is a portfolio/demo application. Handling real health information in production would additionally require a formal compliance review, encrypted backups, audit logging, access reviews, and a managed database — authentication alone does not make a system compliant.

## Tests

Role-based API tests use fictional records in a separate test database:

```powershell
python manage.py test api -v 2
```

The suite (43 tests) covers Administrator/Viewer login, client CRUD and workflow permissions, Admin Notes isolation, session persistence across refresh-like requests, logout protection, inactive-account rejection, sensitive-field exclusion from list payloads, password-change rules, BCBA dropdown selection/validation on the BCBA steps, and workflow autosave identity (spoof-proof completed-by/last-edited with automatic date on In Progress/Completed). The same suite and a frontend production build run in GitHub Actions CI on every push and pull request.

## Deployment Notes

No deployment is configured yet. Before deploying:

1. Set production environment variables (`DJANGO_DEBUG=false`, real `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_SECURE_SSL=true` behind HTTPS).
2. Run `python manage.py collectstatic` and serve static files properly.
3. Add a production WSGI server (for example Gunicorn) and static-file handling (for example WhiteNoise or the host's static service). These are **not** in `requirements.txt` yet — add and pin them when choosing a host.
4. Build the frontend with `npm run build` and serve `frontend/dist` from the same origin as the API (or configure CORS/CSRF origins accordingly).
5. Move from SQLite to a managed database (for example PostgreSQL) for multi-user production use, and set up encrypted backups.
6. Seed only fictional demo data; create demo Administrator/Viewer accounts with throwaway passwords.

See `docs/PRODUCTION_CHECKLIST.md` for the full pre-deployment checklist.

## Future Scope

- PostgreSQL and cloud deployment with HTTPS.
- Workflow file attachments in the React UI (currently in legacy pages).
- Performance-workbook upload in the React dashboard (currently in legacy pages).
- Audit log of record changes.
- Email/notification reminders for upcoming expected start dates.
- Automated frontend tests.
