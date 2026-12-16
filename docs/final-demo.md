# Final demo: preparation and a 75-second walkthrough

Use a disposable local installation. Do not run DELETE requests against valued data.
The project is an API, not a separate public website. Browsable DRF pages, Postman
and `/admin/` are sufficient to demonstrate the actual implementation.

## Before the exam

1. Open GitHub → `LukaModric19KING/eventhub` → branch selector → **final**.
   Open `README.md`, this guide, `docs/erd.svg`, and the final defense guide.
   Download code with **Code → Download ZIP**, or clone with Git. A ZIP is a source
   snapshot; it does not contain a virtual environment, secrets or a running server.
2. Complete the README setup with Python 3.12. Set a random local secret in
   `settings/.env`. Run `migrate`, `seed` and `createsuperuser`. Use a local password
   of your choice; nobody can provide an existing admin password from this repository.
3. In separate terminals activate `.venv`, then start Redis 6391, Django 8001,
   `celery -A settings worker --pool=solo --loglevel=info` and
   `celery -A settings beat --loglevel=info`. Keep email on the console backend.
4. Open `http://127.0.0.1:8001/api/events/v1/events` in a browser. JSON is success,
   not a missing website. `/admin/` uses your superuser account.
5. In Postman click **Import → Files**, select `docs/eventhub.postman_collection.json`.
   Open the collection → **Variables**; set `base_url` to `http://127.0.0.1:8001`.
   Keep token/password variables local and clear them before sharing/exporting.
6. For seed owner/reader login, obtain the demo-only password locally from the
   `DEMO_PASSWORD` constant in `apps/auths/management/commands/seed.py`. Do not use
   it for real accounts. Execute `login` with the appropriate email and password.
   Its test script copies JWT response headers into collection variables.
7. Read IDs from API responses. Set `venues_id`, `events_id`, `bookings_id`, etc.
   Never assume that IDs are1. Use future ISO times for event/closure creation.
   Seed is repeatable but intentionally does not move previously created dates;
   for a later rehearsal use fresh disposable data or create a new future event.
8. Rehearse the entire demonstration, download presentation/PDF, and upload the
   required file to Teams before the exam. Confirm individual-defense permission.

## Demonstration timing

| Time | Action | What to explain |
|---|---|---|
| 0–15s | GET `/api/events/v1/events?topic=web&min_available=2&page_size=5` | Validated discovery, custom page metadata |
| 15–30s | Expand one result | FK summaries, localized topics, SQL seat/rating annotations; no public emails |
| 30–45s | Reader login; PATCH `/api/auths/v1/users/me` with `{"preferred_language":"KZ"}`; GET events using the JWT | Stored preference wins; `Content-Language: kk` |
| 45–60s | Show owner-only draft update or staff-only Topic POST; show a forbidden reader write | Separate input/output and object/role permissions |
| 60–75s | Open `tests/test_final_discovery.py` and `tests/test_concurrency.py`; show fresh test output | Stable query count and last-seat protection are tested |

Restore language to EN before continuing the English presentation. Never read a JWT
out loud or leave token variables on the projector. If a prepared action depends on
a particular role/state, rehearse it; a409 is a business conflict, not necessarily a bug.

## Demonstrating the new Topic CRUD separately

Login as the local staff/superuser account. POST `/api/events/v1/topics` with
`slug`, `name_en`, `name_ru`, `name_kk`; the Postman example saves `topics_id`.
Create or PATCH an owned **draft** event with `"topics":[<id>]`. Read the event:
the response has a localized nested Topic and computed statistics. Topic DELETE
now returns 409 because it is referenced. Remove it from the draft with
`"topics":[]`; DELETE the unused Topic then returns 204. Reader writes return403.
Do not attempt to modify a published event's topics; immutability is deliberate.

## If something does not work

- Browser cannot connect: Django must be running on the same computer and port.
- Connection refused from Redis: start the6391server and check env URLs.
- Celery command missing: activate the environment where requirements were installed.
-401: login again and check the Bearer header; 403: wrong role; 404: hidden/missing ID;
  400: inspect field errors; 409: invalid state/capacity/reference; 429: wait for the
  rate window; 503: inspect the stated dependency failure before retrying a write.
- Topic list absent: ensure the **final** branch and run migrations, including 0003.
- Last-seat test skips on SQLite: use PostgreSQL test settings for that test.
- Emails are in the worker console, not an inbox. No real SMTP was configured.

If internet fails, use downloaded PDF and local code. A printed old test report does
not prove that a newly modified version passes: rerun the relevant test after changes.
