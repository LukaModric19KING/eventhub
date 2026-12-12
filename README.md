# EventHub

Five-app Django reference project: auths, venues, events, bookings, reviews.
Proposed topic; no instructor approval, team participation or submission claimed.
Implementation assistance must be disclosed according to course policy; the student
must understand and be able to defend the code. Commits use a local development identity.

![ER diagram](docs/erd.svg)

## Setup (Python 3.12)

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements/dev.txt
cp settings/.env.example settings/.env
# Set a random EVENTHUB_SECRET_KEY. Never commit .env.
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8001
python manage.py test tests
ruff check .
```

Settings chain: manage.py/WSGI/ASGI → settings.env.local/prod → base → conf/.env;
EVENTHUB_ENV_ID selects SQLite local or PostgreSQL production. Production database
configuration uses EVENTHUB_DB_NAME/USER/PASSWORD/HOST/PORT. Production deployment is
not tested. All service email defaults to the console; no real SMTP or credentials.
Admin registers every model with Unfold, search, filters and related loading. Business
records are read-only in admin so state/capacity rules cannot be bypassed; use the API
for transactional writes. User management remains available to superusers.
