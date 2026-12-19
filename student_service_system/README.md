# Student Service Request and Resolution Management System

A Django 5.2 project for student requests, staff workflows, weekday-hour SLAs, audit history, reporting, and a small knowledge base. It uses SQLite for local development and Django templates with Bootstrap 5 and Chart.js.

## Windows setup (run from `D:\secure-ai-campus-assistant\student_service_system`)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_initial_data
python manage.py seed_demo_data
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000`. Student registration is open and signs students in immediately. The shared login page lets users choose Student, Staff, or Admin; the selected role must match the account's assigned portal role. `seed_demo_data` adds sample tickets and help articles plus local `.demo` accounts. `seed_demo` creates the presentation accounts; with `DEBUG=True`, the login page displays Student, Staff, and Admin credentials. `DEMO_ADMIN_PASSWORD` can override the local Admin demo password; otherwise it defaults to `12345678` only in debug mode. Never use the Staff or Admin demo accounts on a public deployment. The Admin demo role is not a Django superuser. Create actual Staff or Admin accounts through Django admin with unique passwords.

To run tests or check the project:

```powershell
python manage.py test
python manage.py check
```

## Roles and workflow

- **Student:** register, submit and track tickets, see request summaries and workflow progress, comment on their own requests, and search knowledge articles.
- **Staff:** search and filter the ticket queue, assign cases, add resolution notes, move tickets one step at a time, comment, and manage knowledge articles.
- **Admin:** all staff actions plus management metrics, ticket audit history, and Django administration.
- The portal layout, request forms, queue, help center, and reporting screens are responsive for desktop and mobile use.
- Ticket states advance in order: New → Assigned → In Progress → Resolved → Closed. Closing requires a resolution note.
- Duplicate title matching is case-insensitive, scoped to the current student, and covers the previous 24 hours. The user must confirm before another matching ticket is created.
- SLA hours are elapsed weekday hours. Weekend time is skipped; these are not limited to business opening hours or holidays. Rules and categories are created with `seed_initial_data`.
- The audit signal records creation and status transitions only. Ordinary edits and comments are intentionally not treated as status events.

## Project layout

```text
student_service_system/
├── config/                 # Django settings and project routing
├── portal/                  # Domain models, forms, views and templates
│   ├── management/commands/ # Starter setup and local demo-data commands
│   ├── static/               # Portal styles and visual assets
│   ├── templates/           # Registration, ticket, staff, reporting, KB pages
│   ├── tests/               # Workflow, SLA and reporting tests
│   ├── utils/sla.py         # Weekday-hour due-date calculation
│   ├── views/               # Auth, student, staff, reporting, audit and KB
│   ├── admin.py
│   ├── models.py
│   └── signals.py
├── manage.py
└── requirements.txt
```

## Deployment notes

### PythonAnywhere provider subdomain

The project is prepared for a small Django deployment on PythonAnywhere's provider subdomain. It keeps SQLite for this demo-scale deployment and serves collected static files through PythonAnywhere's static-file mapping. For a larger production workload, move to a managed database such as PostgreSQL.

1. Push this repository to GitHub, then in a PythonAnywhere Bash console clone it:

   ```bash
   cd ~
   git clone https://github.com/koistd/campus-service.git
   cd ~/campus-service/student_service_system
   ```

   For an existing checkout, run `git pull` from the repository directory instead. Keep the account's WSGI configuration private; do not commit its secret key.
2. Create a Python 3.11 virtual environment, install `requirements.txt`, and create a persistent database directory outside the checkout:

   ```bash
   mkvirtualenv --python=/usr/bin/python3.11 student-service-venv
   cd ~/campus-service/student_service_system
   pip install -r requirements.txt
   mkdir -p ~/data
   ```

   If you upload the folder under a different name or path, use that path in the next steps.
3. Generate a unique secret key with `python -c "import secrets; print(secrets.token_urlsafe(50))"`. Keep it private. In the PythonAnywhere Web tab, create a manual Django web app using Python 3.11 and select the virtual environment above. Replace the WSGI file contents with the following, substituting your username, project path, and generated key:

   ```python
   import os
   import sys

   project_home = "/home/YOURUSERNAME/campus-service/student_service_system"
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
   os.environ["DJANGO_DEBUG"] = "0"
   os.environ["DJANGO_SECRET_KEY"] = "PASTE_YOUR_PRIVATE_GENERATED_KEY"
   os.environ["DJANGO_ALLOWED_HOSTS"] = "YOURUSERNAME.pythonanywhere.com"
   os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://YOURUSERNAME.pythonanywhere.com"
   os.environ["DJANGO_DB_PATH"] = "/home/YOURUSERNAME/data/student_service.sqlite3"

   from django.core.wsgi import get_wsgi_application

   application = get_wsgi_application()
   ```

4. In a new Bash console, activate the virtual environment and export the same settings used by WSGI. Console commands do not inherit variables from the WSGI file, so these exports ensure migrations create the persistent database configured above:

   ```bash
   cd ~/campus-service/student_service_system
   workon student-service-venv
   export DJANGO_DEBUG=0
   export DJANGO_SECRET_KEY='PASTE_THE_SAME_PRIVATE_GENERATED_KEY'
   export DJANGO_ALLOWED_HOSTS='YOURUSERNAME.pythonanywhere.com'
   export DJANGO_CSRF_TRUSTED_ORIGINS='https://YOURUSERNAME.pythonanywhere.com'
   export DJANGO_DB_PATH='/home/YOURUSERNAME/data/student_service.sqlite3'
   python manage.py migrate
   python manage.py seed_initial_data
   python manage.py seed_sample_data --confirm-production
   python manage.py seed_demo
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   ```

   Replace all placeholders with your actual values. `seed_sample_data --confirm-production` adds fictional tickets and articles using inactive, passwordless sample identities. With `DEBUG=0`, `seed_demo` creates only the limited Student demo account; the login page does not display Staff or Admin accounts or credentials. Do **not** run `seed_demo_data` on the public deployment.
5. In the Web tab, set the source code and virtualenv paths. Add a static-files mapping from `/static/` to `/home/YOURUSERNAME/campus-service/student_service_system/staticfiles`, then reload the web app. Visit `https://YOURUSERNAME.pythonanywhere.com`, register a student account, and use the Django admin to assign real staff/admin roles.

The production settings fail fast if the secret key or allowed-host list is missing, turn on HTTPS-only redirects and secure cookies when `DJANGO_DEBUG=0`, and allow a separate persistent SQLite path via `DJANGO_DB_PATH`. Bootstrap and Chart.js are loaded from public CDNs in the templates. Review Django's deployment checklist and verify the site after configuring the account.
