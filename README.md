# OneGov — Unified Government Services Portal

OneGov is a Django academic demonstration of a unified public-services portal. It models three fictional departments using shared citizen profiles, a centralized application workflow, and in-app notifications. It does **not** connect to government databases or external government APIs.

## Technology

- Python and Django
- Django templates, HTML, CSS, JavaScript
- PostgreSQL on Render (SQLite for local development)
- Django authentication and admin

## Run locally

The ignored `.env` file contains development defaults. Leave `DATABASE_URL`
empty to use SQLite. Run the following from the project directory:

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

## Deploy to Render

The root `render.yaml` defines a Django web service and PostgreSQL database.
Push this repository to GitHub, create a new **Blueprint** in Render, and
select the repository. Render provisions the services, installs dependencies,
collects static files, and runs migrations when the web service starts.

The Blueprint generates `DJANGO_SECRET_KEY` and wires `DATABASE_URL` to the
database's private connection URL. The app reads Render's assigned hostname
automatically. For a custom domain, add it to `DJANGO_ALLOWED_HOSTS` and add
`https://your-domain.example` to `DJANGO_CSRF_TRUSTED_ORIGINS` in the Render
service environment. The local `.env` file is ignored by Git and is not used
for Render deployments; never place production credentials in it or commit it.

The Blueprint uses paid, persistent Render plans so the database does not
expire. Review the selected plans and pricing before creating the Blueprint.
After deploying, create an admin account from the Render Shell:

```sh
python manage.py createsuperuser
```

Do not run `seed_demo` in production: it creates accounts with published demo
passwords. For production verification, run `python manage.py check --deploy`
with the Render service's environment variables.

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
