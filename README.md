# OneGov — Unified Government Services Portal

OneGov is a Django academic demonstration of a unified public-services portal. It models three fictional departments using shared citizen profiles, a centralized application workflow, and in-app notifications. It does **not** connect to government databases or external government APIs.

## Technology

- Python and Django
- Django templates, HTML, CSS, JavaScript
- SQLite
- Django authentication and admin

## Run locally

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Citizen | `citizen@onegov.demo` | `CitizenDemo2026!` |
| Revenue department reviewer | `reviewer@onegov.demo` | `ReviewDemo2026!` |

Use the Django admin at `/admin/` after creating a superuser with `python manage.py createsuperuser`. Department staff can only review applications belonging to departments assigned to them in the Django admin.

For deployments, set a private `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=0`, and configure `DJANGO_ALLOWED_HOSTS` as a comma-separated host list. The built-in fallback key is only for local development.

## Features

- Registration, email-based login, logout, and centralized citizen profile.
- Revenue, Social Welfare, and Civil Registration service directory.
- Service-specific application forms, generated reference IDs, application tracking, and department remarks.
- Citizen dashboard, profile editing, application search/filtering, and notifications.
- Department reviewer dashboard with assigned-department access control.
- Authenticated internal JSON endpoint at `/api/applications/`, scoped to the signed-in citizen or assigned staff departments.
- Responsive interface, accessible navigation, Django CSRF protection, and custom 404 page.

## Sample data

`python manage.py seed_demo` creates the three fictional departments and services, a demo citizen, a revenue reviewer, and a sample application. It is safe to rerun. The published credentials are for local classroom demonstrations only; do not use them in a deployed environment.

## Tests

Run the focused workflow and access-control tests with:

```powershell
python manage.py test portal
```
