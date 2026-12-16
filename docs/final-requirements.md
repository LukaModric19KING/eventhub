# Final examination: implementation and evidence

This branch extends the actual Endterm baseline `743cf43` and preserves the earlier
Midterm/Endterm refs. It is an assisted reference implementation for study and defense.
No team membership, tracking history, instructor acceptance or submission is claimed.

## What changed for the final

- Separate read/write serializers for User, Venue, VenueClosure, Event, Booking,
  Review and the new Topic. Relations retain scalar IDs on writes and earlier reads.
- Topic has a unique slug and required English/Russian/Kazakh names. Events have
  a genuine M2M relation. Public reads, staff-only writes, locked assignment/deletion,
  and 409 when deleting a referenced topic preserve classification history.
- Validated GET filters cover every collection. Unknown/repeated parameters,
  malformed values and inverted ranges produce 400; authorized visibility is applied
  before filters. DRF's `format=json` remains compatible.
- A custom paginator handles all collections, including staff users: default 20,
  limit 100, deterministic ordering, and page metadata.
- Event read output includes safe FK summaries, localized topics, reserved/available
  seats, review count and average rating. Separate SQL subqueries avoid multiplying
  aggregates across reverse relations. Joins/prefetch prevent per-row queries.
- Event discovery is live so seat holds expire immediately without stale cache
  results. Public venue/topic caches, locale cache, verification and rate limits remain.
- Topic admin, migration, seed fixtures, ERD, Postman and regression tests accompany
  the feature. Production app interfaces have type annotations; no dependency added.

## Technical criteria

The supplied final instructions have 19 technical criteria worth 30 points total.
This table identifies evidence; it does not predict the examiner's score.

| # | Criterion | Implementation / evidence | Limit or human action |
|---|---|---|---|
| 1 | ERD and course settings | [ERD](erd.svg), [editable Mermaid](erd.mmd), `settings/base.py`, `settings/env/` | Production deployment not verified |
| 2 | Course folder structure | `apps/`, `settings/env/local.py`, `prod.py`, `base.py`, `conf.py`, `bootstrap.py` | Use the supplied env example |
| 3 | Fully configured models | Seven concrete models; verbose names, ordering, choices, checks, FK deletion rules and uniqueness | Cross-row business rules live in services |
| 4 | PEP8 and typing | Ruff checks/format; typed production interfaces | No claim of a static type-checker run |
| 5 | Custom permissions each app | Five `apps/*/permissions.py` modules; `ResourceViewSet.object` explicitly checks objects | Staff is trusted; use test accounts |
| 6 | Custom user + JWT | Email-based User; SimpleJWT; header-only access/refresh tokens | Never show real tokens during defense |
| 7 | Rich model admin | Unfold admin classes for all seven models, searches/filters/fieldsets/actions | Business forms intentionally read-only; writes use API/services |
| 8 | Individual POST/GET serializers + filters | `*ReadSerializer` / `*WriteSerializer`; query serializers in `apps/filters.py` | Input fields are intentionally narrower than output |
| 9 | Nested FK/M2M/annotated fields | Event read serializer + `apps/events/queries.py` | No public nested email/password fields |
| 10 | Actual Actarum work, epics, sprints, recordings, team management | [Honest tracking plan](actarum-plan.md); Git evidence exists | **Not fulfilled by code. No verified final-session Actarum records or recordings** |
| 11 | Optimized queries | `select_related`, `prefetch_related`, correlated aggregates; constant event-list query test | Three queries for tested1/10 event cases; not a load benchmark |
| 12 | Seed all models | `python manage.py seed`; seven-model idempotence test | Disposable local demo data only |
| 13 | Useful delayed/periodic Celery per app | Five on-demand +five periodic tasks; `settings/schedules.py` | Console email; no durable outbox/exactly-once delivery |
| 14 | Custom paginator | `apps/pagination.py`, shared collection mixin | Page size1–100; beyond-last-page404 |
| 15 | Localization/i18n whole system | Translated data, en/ru/kk messages/admin/tasks, locale middleware/JWT, catalogs | Human Kazakh-language review advised |
| 16 | Reduce duplication | CollectionMixin, ResourceViewSet, LocalizedSerializer, rate-limit decorator, common service helpers | Plain explicit ViewSets retained |
| 17 | Redis | Cache, preferred language, atomic one-time tokens, atomic fixed-window limits, Celery | Separate databases/queues; local service required |
| 18 | Endpoint coverage at least Practice4 | 54 Postman request examples across seven model resources and actions | Examples are not an ordered batch runner or54distinct endpoints |
| 19 | Endterm requirements retained | Five apps, transactional booking, EN/RU/KZ, per-app tasks/permissions/admin, original tests | Actual team/Actarum/approval remain human requirements |

## Presentation and course delivery

English presentation covers title, contents, introduction/relevance, architecture,
models, states, final changes, API contracts, Redis, Celery, localization, verification,
Actarum status and conclusion. Notes/scripts support a presentation plus short demo
inside10minutes. The exam instructions allow additional code/theory questions.

The owner must download the presentation/PDF, check it opens on the presentation
computer and upload it to the MS Teams Final Exam Assignment **before the exam**.
The instruction describes4–5 students per group; the owner reports individual work.
Individual/late-defense permission has not been provided. No members or approvals
are invented. The two supplied Structure PDFs were truncated and unreadable; the
intact examination DOCX and 11-page EATLY sample informed this preparation.

## Reproduce checks

Follow the README setup. Use only disposable Redis DBs12–14 and a disposable
PostgreSQL database. The test settings refuse unsafe non-isolated service setup.

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py compilemessages --ignore=.venv --ignore=.serena
ruff check .
ruff format --check .
DJANGO_SETTINGS_MODULE=settings.env.test python manage.py test tests
EVENTHUB_TEST_DB_PORT=5492 DJANGO_SETTINGS_MODULE=settings.env.postgres_test python manage.py test tests
```

Final measured results and exact source revision are recorded in
[verification](final-verification.md). Outer private evidence logs are deliberately
excluded from the public repository.
