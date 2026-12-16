# Final verification — 17 December 2026

Tested production source: `b9df791` (the same implementation as the test working
tree). Documentation and presentation commits may follow this source revision.
Python 3.12, Django 5.2; PostgreSQL 14.22 on an isolated local port 5492; real
Redis on 6391. No production or non-disposable data was used.

| Check | Actual result |
|---|---|
| PostgreSQL full Django suite | **44/44 passed**,15.766s, exit 0 |
| SQLite full Django suite | **43 passed +1 intentional PostgreSQL-only skip**,44 total,15.148s, exit 0 |
| Last-seat concurrency | Two simultaneous threads: one reservation, one capacity conflict; PostgreSQL PASS |
| Event-list query budget | Three SQL queries with 1 event and with 10 events, including nested topics |
| Django check / migration drift | No issues; no changes detected; exit 0 |
| Ruff check / format | Passed; 114 Python files formatted at the final source checkpoint |
| Dependency consistency | pip check: no broken requirements |
| Type annotation audit | No missing function parameter/return annotations in production `apps/` (excluding migrations) |
| Catalogs | RU/KK messages extracted, reviewed for new query/topic strings, compiled; EN/RU/KK query-error regression PASS |
| API inventory |55 distinct supported method/path pairs (54 resource/action pairs + token refresh), excluding HEAD/OPTIONS; 54 Postman examples, including repeated routes with different query scenarios |

## Real HTTP and service integration

A fresh disposable PostgreSQL database was migrated and seeded twice without
duplication. Initial counts: 3 users,2 venues,1 closure,3 events,3 topics,2 bookings,
1 review. A real local HTTP server, Redis, Celery worker and separate beat process
were started. This was additional integration evidence, not an eager/mocked worker.
This whole-service run covered source `4b8f40e`; the final pagination-only correction
in `b9df791` was then verified by the complete suites on both backends.

- Public event discovery returned 200, one matching event,18 available seats and
  two nested topics; private organizer email was absent.
- Login delivered JWTs in headers; refresh worked without body tokens.
- A stored KZ preference overrode a ru header; `Content-Language: kk` and the
  translated Topic were observed. The Redis language-cache key was populated.
- A reader's Topic write returned 403; staff creation201; owner draft association200;
  referenced deletion409; detach200; unused-topic deletion204.
- Repeated parameters returned 400; DRF `format=json` returned 200.
- Public cache keys were populated in real Redis.
- Verification confirmed once with 200; replay returned 400. Raw tokens were not
  recorded in the public report. Wrong login input returns 400 validation errors;
  unauthenticated access to protected resources is 401.
- A real HTTP rate window returned 429 with Retry-After; the Redis key had a
  positive TTL.
- All five on-demand tasks were delivered through Redis and completed by the
  worker: verification email, closure notification, event notification, booking
  notification and low-rating alert.
- All five beat jobs executed: unverified reminder, upcoming closure reminder,
  event completion, hold expiry and review digest. Database checks observed
  COMPLETED/EXPIRED states and all three relevant reminder/digest timestamps.
- Integration schedules were accelerated to 2 seconds in private smoke settings;
  the committed production intervals remain 60 seconds/hourly/daily.
- Owned HTTP, worker and beat processes were stopped in cleanup.

The final integration run exited0. Earlier harness runs exposed two verification
script assumptions (Redis wrapper API and invalid-login 400), which were corrected
before the final fresh-database run. They did not require an application workaround.
Raw worker logs remain private because console verification emails contain tokens.

## Independent review

The read-only whole-change review found no Critical or Important code defect.
Minor corrections: decimal pagination spellings were accepted by validation but
reparsed inconsistently by DRF; the new regression reproduced both cases and the
fix now returns 400. The inventory includes the separate token-refresh endpoint,
and the demo now correctly requires owner authentication to read an unpublished draft.

## Final presentation and preparation files

The [download folder](final/README.md) contains the 14-slide English PDF and
editable PowerPoint, an 18-page Russian defense guide and a three-page English
script. The PowerPoint passed package/layout/font checks and first-party import:
zero findings/warnings, five editable native tables, and notes on all 14 slides.
In a disposable copy, the first and last cells of each table were edited, exported,
reimported and read back. Notes retain bold headings, native bullets and source links.

Bundled LibreOffice converted the PowerPoint into PDF. PDF pages were rendered
for visual review; text extraction/bounds checks found no replacement characters
or out-of-page text. The Russian guide has 15 clickable chapter bookmarks and
selectable commands. Native Microsoft PowerPoint UI compatibility has not been
tested; check the files on the actual examination computer before presenting.
Recorded machine-readable sizes/checksums are in [the manifest](final/manifest.json).

Owned test Redis/PostgreSQL and the HTTP/worker/beat processes were stopped after
checks. Their private evidence/data were preserved; no shared service was stopped.

## Boundaries

SQLite does not establish PostgreSQL row-lock safety. Query counts are focused
regressions, not load benchmarks. No production deployment, SMTP delivery, recovery
exercise, durable outbox or exactly-once email guarantee is claimed. Test settings
use disposable Redis DBs12–14; service smoke used separate DBs9–11 and its own queue.

No verified final-session Actarum tasks/sprints/recordings, team participation,
individual/late-defense approval, Teams upload or successful university defense
is claimed. These requirements remain manual. The final report records publication
and artifact validation separately, after their actual verification.
