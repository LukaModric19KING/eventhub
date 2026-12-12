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
DJANGO_SETTINGS_MODULE=settings.env.test python manage.py test tests  # start Redis first
ruff check .
```

Settings chain: manage.py/WSGI/ASGI → settings.env.local/prod → base → conf/.env;
EVENTHUB_ENV_ID selects SQLite local or PostgreSQL production. Production database
configuration uses EVENTHUB_DB_NAME/USER/PASSWORD/HOST/PORT. Production deployment is
not tested. All service email defaults to the console; no real SMTP or credentials.
Admin registers every model with Unfold, search, filters and related loading. Business
forms are read-only in admin; verified superusers have publish/cancel actions using the
same transactional services. Use the API for other business writes. User management remains available to superusers.

## API

All routes have no trailing slash. Send JSON (`Content-Type: application/json`).
JWT in `Authorization: Bearer <access>`. Public register/login return profile data;
login sends `X-Access-Token` and `X-Refresh-Token` headers, never body tokens.
Refresh: POST `/api/auths/v1/token/refresh`, JSON `{"refresh":"..."}`, access header only.
Access lifetime 15 minutes; refresh one day. Unverified users may log in but cannot
publish events or book seats. Registration queues verification email; local demo users
owner@example.com / reader@example.com are already verified by seed. Their demo-only
password is the `DEMO_PASSWORD` constant in apps/auths/management/commands/seed.py.
Never use demo credentials outside a disposable local installation.

| Resource | Collection | Detail | Additional endpoints |
|---|---|---|---|
| User | `/api/auths/v1/users`: GET staff, POST staff | `/{id}` GET/PATCH/PUT/DELETE self/staff | `/register`, `/login`, `/me` GET/PATCH, `/verification-request`, `/verification-confirm` POST |
| Venue | `/api/venues/v1/venues`: GET/POST | `/{id}` GET/PATCH/PUT/DELETE | Active venues public |
| VenueClosure | `/api/venues/v1/closures`: GET/POST | `/{id}` GET/PATCH/PUT/DELETE | Related owner/organizer/staff read |
| Event | `/api/events/v1/events`: GET/POST | `/{id}` GET/PATCH/PUT/DELETE | `/{id}/publish`, `/cancel` POST; `/availability`, `/ratings` GET |
| Booking | `/api/bookings/v1/bookings`: GET/POST | `/{id}` GET/PATCH/PUT/DELETE | `/{id}/confirm`, `/cancel` POST |
| Review | `/api/reviews/v1/reviews`: GET/POST | `/{id}` GET/PATCH/PUT/DELETE | Per-event ratings above |

Lists use deterministic ordering and 20/page (User list is staff-only, unpaginated).
Create returns 201, read/change 200, delete 204, invalid input 400, unauthenticated 401,
forbidden 403, hidden/invalid identifier 404, business conflict/protected delete 409,
sensitive Redis service outage 503. Resource PUT requires complete writable fields;
User PUT shares the safe partial-profile behavior. Primary keys and machine statuses
are stable; `status_label` is localized. No public nested emails or password hashes.

| Scope | Read | Create/update/delete |
|---|---|---|
| Users | Self; staff can inspect users | Register public; profile names/language only; staff safe creation/deletion, no role or verification escalation through profile API |
| Venues | Active public; inactive owner/staff | Owner/staff; owner set from request |
| Closures | Related venue owner/organizer/staff | Venue owner/staff |
| Events | Published/completed public; organizer/staff/booker can see related private history | Verified venue owner/staff creates; organizer/staff mutates drafts; publish/cancel are separate validated transitions |
| Bookings | Booking user/staff only | Verified user creates; owner/staff changes pending quantity or confirms/cancels; deletes terminal bookings only, preserving review evidence |
| Reviews | Completed-event reviews public; staff sees all | Confirmed attendee after completion creates; author updates/deletes; staff moderates |

Every app implements its own has_permission/has_object_permission and each object
path explicitly checks permissions. Visibility is filtered before retrieval. Profile
writes ignore email, roles, verification timestamps, password/hash and IDs. Self delete
requires password confirmation; last superuser and referenced users are protected.
Staff role/verification management is limited to trusted admin operators.

## Input examples

A venue requires `name_en/name_ru/name_kk`, `description_en/description_ru/description_kk`,
`address`, positive `capacity`; `is_active` defaults true. A closure requires `venue`,
`starts_at/ends_at` ISO timestamps and `reason_en/reason_ru/reason_kk`. Event creation
requires venue, title and description in three languages, starts_at/ends_at and capacity.
Booking input: `{"event":1,"quantity":2}`; update quantity only while pending.
Review input: event, rating 1–5, body_en/body_ru/body_kk. All three text translations
are required on creation and cannot be blank; PATCH may update selected translations.

## Business rules and transactions

Capacity is positive, event capacity cannot exceed venue capacity, and end follows start.
Closures uniformly reject any overlapping published event. Publishing and booking reject
closed/inactive venues. Cancel published events before closing/deactivating their venue.
Event hosting requires venue ownership/staff; event venue is immutable. Drafts are editable;
published/cancelled/completed records preserve their history. Event cancellation cancels
active bookings and queues notifications after commit. Events with bookings/reviews and
referenced users/venues use PROTECT; delete drafts/unreferenced records to demonstrate CRUD.

Reservations count confirmed seats plus unexpired pending seats. A hold lasts 15 minutes;
expired holds do not consume capacity even before beat, and stale rows are expired before
new reservations. Only one pending/confirmed booking per user/event is permitted by a
partial database uniqueness constraint. Confirmation requires an eligible upcoming event
and unexpired hold. Completed-event bookings cannot be cancelled to erase review evidence.
Reviews need a confirmed booking at a completed event; unique author/event, rating 1–5.

State-changing services use transaction.atomic and acquire venue then event row locks.
PostgreSQL concurrency is exercised by a two-request last-seat integration test. SQLite
cannot provide the same row-lock guarantee and is intended for single-user local study.
Expected uniqueness/state/deletion conflicts are explicit API errors. Notifications use
on_commit; if the broker fails after commit, the API reports 503 stating that data was saved
and the write must not be repeated. There is no durable outbox or exactly-once guarantee;
operators must retry failed notification delivery. Console email is local-only.

## Redis, rate limiting and cache

```sh
redis-server --bind 127.0.0.1 --port 6391 --save '' --appendonly no
celery -A settings worker --pool=solo --loglevel=info
# Another activated terminal:
celery -A settings beat --loglevel=info
```

Redis defaults: cache DB2, broker/results DB3, token/rate DB4, queue eventhub-coursework.
BLOG uses DB0; tests use isolated DB12/13/14 and queue eventhub-tests. Set project-prefixed
URLs in settings/.env. Result TTL is 300 seconds. Public venue/event lists cache for
120 seconds by resource/language/query hash and generation; mutations invalidate the
generation on commit. Private/editor responses are never shared in the public cache.
Public cache outage falls back to DB; language cache falls back to stored preference.
Language keys `eventhub:lang:<user_id>` expire after 300 seconds and invalidate on change.
Verification tokens are random, stored under a SHA256 token key for 900 seconds, atomically
consumed via Lua, and returned only in the local email. API responses never expose them.
No password or raw JWT is stored in Redis by application code.

`rate_limit(scope=..., limit=..., period=...)` uses seconds: 1=per second, 60=per minute.
Atomic Lua INCR+EXPIRE implements a fixed window per action and hashed identity. Scope
user requires authentication; ip uses REMOTE_ADDR; user_or_ip uses the verified user or
REMOTE_ADDR. X-Forwarded-For is ignored. Login 20/min user_or_ip, registration/confirmation
10/min IP, verification resend 2/min user, booking create 10/min user. Exceeding limits
returns 429 with Retry-After; Redis outage gives 503 for sensitive rate-limited actions.
Tests exercise all scopes, 1/60-second periods, TTL, identity isolation and outage policy.

## Celery business tasks

| App | On demand and trigger | Periodic task / interval |
|---|---|---|
| auths | send_verification_email(user_id): register/resend | remind_unverified_users: active unverified older than 24h, once; hourly |
| venues | notify_closure_created(closure_id): create/update closure, notify owner | remind_upcoming_closures: next 24h, once; hourly |
| events | notify_event_change(event_id, change): publish/cancel/complete, organizer and bookers | complete_finished_events: published ended events; 60s |
| bookings | notify_booking_status(booking_id, status): reserve/update/confirm/cancel/expire; current DB state used | expire_pending_bookings: release expired holds; 60s |
| reviews | notify_low_rating(review_id): new rating <=2, organizer alert | send_review_digest: unsent reviews grouped per event/organizer; daily |

Beat schedules use Asia/Almaty. Each app registers separate tasks; worker and beat are
separate processes. Tasks pass scalar IDs, load current records, safely skip deleted IDs,
and send meaningful localized console emails. Periodic reminder/digest timestamps and
state filters prevent routine duplicates. Delivery is at least once if a worker crashes
after send but before persisting its flag. Do not use real SMTP for the course demo.

## Localization

User codes EN/RU/KZ map to Django en/ru/kk. Explicit business-data translations use suffixes
en/ru/kk. Anonymous supported Accept-Language defaults EN. Authenticated stored preference
wins: own middleware handles session users after AuthenticationMiddleware, and the JWT
authentication class activates the same helper only after verified JWT authentication.
Response Content-Language reflects the final selection; middleware deactivates locale
in finally, preventing cross-request leaks. Authorized editors see translation fields;
public reads receive localized name/title/body/description/reason. Missing text fallback
is explicitly English, but writes require all three translations. Names, IDs, emails,
addresses, ISO timestamps and protocol keys are not artificially translated.

Own validation, choice labels and task messages use gettext; real ru/kk .po and compiled
.mo catalogs are committed. English is the source locale. Django/DRF/Unfold supply their
own framework translations. Translation quality should be reviewed by a fluent Kazakh
speaker before real publication. This interpretation of 'all backend data' covers business
text and user-facing labels/messages, not source identifiers or personal data.

```sh
python manage.py compilemessages --ignore=.venv
# With dedicated localhost Redis running:
DJANGO_SETTINGS_MODULE=settings.env.test python manage.py test tests
# Optional disposable PostgreSQL: role coursework, port5491, database eventhub_verify
DJANGO_SETTINGS_MODULE=settings.env.postgres_test python manage.py test tests
python manage.py check
python manage.py makemigrations --check --dry-run
ruff check .
```

Tests must use disposable Redis DBs 12–14; they delete only their test prefixes, never
flushall. The default test suite uses real Redis. Tests cover each on-demand/periodic task,
permissions, all-model CRUD paths, business states, localized validation/data/status,
cache invalidation, one-time tokens and last-seat concurrency on PostgreSQL. Validation
evidence lives in the outer workspace work/status; no private logs are published here.

[Postman collection](docs/eventhub.postman_collection.json) · [Defense study notes](docs/defense.md)
· [Proposed Actarum plan](docs/actarum-plan.md).

## Human course requirements

The required team of exactly five real students, shared spreadsheet, KBTU email verification,
instructor team-lead permissions, actual Actarum activity, late/solo permission and defense
cannot be satisfied by code. No membership, approval, dates or activity has been invented.
GitHub repository: https://github.com/LukaModric19KING/eventhub. Publication is authorized by its owner; course acceptance remains a separate human requirement.

Admin forbids deletion of any superuser and rejects demotion/deactivation of the last
superuser (with a locked save guard). API deletion separately allows safe deletion when
another superuser remains. `manage.py test` selects isolated service settings automatically;
explicit Django settings remain respected and service tests refuse unsafe default settings.
Event status notifications render current database state, so delayed tasks cannot claim
a stale publish/completion status. Periodic completion takes the same venue/event locks
as cancellation and queues only rows actually transitioned.
