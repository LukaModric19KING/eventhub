# EventHub: English presentation script

Target: about 6 minutes 55 seconds of slides +75 seconds of demonstration, leaving
about 1 minute 50 seconds for questions within a 10-minute slot. Rehearse aloud rather
than reading quickly. The timings are targets, not a recorded rehearsal.

## 1. Title — 20 seconds

Good afternoon. I am presenting EventHub, a backend API for discovering events,
reserving limited seats and reviewing attended events. The final extends the
existing Midterm and Endterm project. Development assistance was used for
implementation, debugging, testing and explanations; the delivered code and
its limitations are available for inspection.

## 2. Contents — 15 seconds

I will explain the purpose, architecture and data model, then the new final
features. After Redis, Celery and localization, I will show verification evidence,
the current Actarum status and a short demonstration.

## 3. Introduction and relevance — 30 seconds

The main users are venue owners, event organizers and attendees. The central
problem is limited capacity: two requests must not reserve the same last seat.
People also need to find relevant events and understand responses in their
language. EventHub combines discovery, a fifteen-minute reservation hold,
confirmation or cancellation, and reviews restricted to confirmed attendees
after an event is completed. This is an API with an admin panel and browsable
DRF pages; it does not include a separate consumer frontend.

## 4. Architecture — 35 seconds

The system has five Django apps: auths, venues, events, bookings and reviews.
Plain DRF ViewSets expose explicit endpoint methods. Services enforce business
rules inside database transactions. PostgreSQL provides constraints and row
locks. Redis handles cache, short-lived security state and the Celery broker.
Notifications are queued after commit. Celery beat schedules periodic work,
while workers execute it. SQLite is convenient for local study, but the
concurrency guarantee is tested on PostgreSQL.

## 5. Models — 40 seconds

There are seven concrete models. User uses a unique email instead of username.
A venue belongs to an owner and has closures and events. A booking connects
a user to an event, and a review connects its author to an attended event.
The final adds Topic, with a unique slug and three translated names. Events
and topics have a many-to-many relation with an automatic join table. Important
history uses protected foreign keys. Constraints validate capacity, intervals,
statuses and ratings. A partial uniqueness rule prevents duplicate active
bookings, and each author can review an event only once.

## 6. States and permissions — 35 seconds

Draft events can be edited, published events accept bookings, and finished
events become completed through a periodic task. Cancellation also cancels
active bookings. A pending booking holds seats for fifteen minutes and may
be confirmed, cancelled or expired. Expired holds stop consuming capacity
immediately, even before beat updates their status. State-changing services
lock the venue before the event. Visibility is restricted before filters run,
and object permissions are explicitly checked.

## 7. Final changes — 35 seconds

The final adds meaningful event discovery and closes API contract gaps.
Every model now has separate input and output serializers. Collection queries
are validated and use the same bounded custom paginator. Event output includes
safe nested foreign keys, translated topics and SQL-calculated statistics.
Discovery supports topic, date and available-seat filters, plus rating ordering.
Regression tests cover these changes and protect the existing workflows.
Earlier Midterm and Endterm branches remain available.

## 8. API contract — 30 seconds

A write accepts writable fields and relation IDs. The service sets ownership
from the authenticated user and validates the operation. A read adds nested
representations and computed fields without exposing private email or password
data. For example, this request selects web-related events with at least two
available seats and a page size of five. Unknown, repeated or malformed query
parameters return field errors instead of being silently ignored.

## 9. Redis — 35 seconds

Venue and topic lists are cached for one hundred twenty seconds by resource,
language and query. Writes invalidate their generation after commit. User
language preferences are cached for three hundred seconds. Verification tokens
expire after fifteen minutes and are consumed atomically once. Rate limits use
atomic Lua operations and return 429 with a retry delay. Public cache failures
can fall back to the database; sensitive security actions fail with 503.
Event discovery stays live because time alone can expire a seat hold.

## 10. Celery — 35 seconds

Each app has useful on-demand and periodic tasks. Accounts send verification
emails and reminders. Venues notify closure changes and upcoming closures.
Events notify state changes and complete finished events. Bookings notify state
changes and expire holds. Reviews alert on low ratings and send digests.
Beat schedules; workers execute. The local backend writes emails to the console.
Notifications use on-commit callbacks, but there is no durable outbox or
exactly-once delivery guarantee.

## 11. Localization — 30 seconds

User codes EN, RU and KZ map to Django locales en, ru and kk. Anonymous requests
use Accept-Language; authenticated requests use the stored preference. Because
JWT authentication happens inside DRF after middleware, the custom JWT class
activates the user's language after authentication. Business text has translated
columns. gettext covers messages, admin labels and task emails. Machine keys
and status codes stay stable. Locale cleanup prevents one request's language
from leaking into another request.

## 12. Verification — 30 seconds

The final verification report identifies the tested revision, database and real
service checks. The PostgreSQL suite includes simultaneous attempts to reserve
the last seat. A query-budget test measures the same three SQL queries with
one event and ten events, including nested topics. This is a focused regression
test, not a production load benchmark. Seed covers all seven models and is
idempotent. I can open the actual tests and explain their assertions.

Before rehearsal, read the exact current counts in `final-verification.md` and
the matching slide. Do not describe an old test result as a newly executed run.

## 13. Actarum — 25 seconds

Actarum is required for project-management evidence. Actual Git commits and
test results are available, but no final-session Actarum tasks, sprint history
or recordings have been verified. Previous project access was blocked by
permissions. This is individual work, and I am not claiming a team or invented
statistics. Actarum access and permission for an individual defense remain
requirements to resolve with the instructor.

## 14. Conclusion — 20 seconds

EventHub now supports discovery, controlled booking and attendance-based reviews
through a consistent multilingual API. I will demonstrate topic and seat filters,
nested output, language selection and access protection, then show the relevant
tests. The source and supplementary material are on GitHub in the final branch.
Thank you. I am ready to discuss the code and the remaining limitations.

## Demonstration — 75 seconds

Follow [the exact request sequence](final-demo.md). Keep browser tabs and Postman
requests prepared. If asked to change code, explain the intended behavior, locate
the relevant serializer/service/query and run the focused regression test after
the change. Do not pretend that a memorized answer proves understanding.
