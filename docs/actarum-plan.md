# Proposed Actarum plan — DRAFT, not executed activity

Topic: EventHub venue/event/booking/review platform. Instructor approval not supplied.
This file proposes work organization; it is not an Actarum export, sprint history or proof
of participation. No assignees or retrospective dates are invented.

| Proposed epic | Tasks and acceptance | Dependencies |
|---|---|---|
| Accounts | Custom user, JWT, verification, language; no privilege escalation | Settings/DB |
| Venues | Translated venues/closures; positive capacity, overlap checks | Accounts |
| Events | Draft CRUD, publish/cancel, completion; immutable business history | Venues |
| Bookings | Holds, capacity, confirm/cancel/expiry; concurrent last-seat test | Events |
| Reviews | Eligibility, rating, moderation and digest; unique attendee/event | Bookings |
| Integration | Redis cache/Lua limits, worker/beat, gettext catalogs, API collection | All apps |
| Validation | Empty migrations, all tests/lint, evidence and defense preparation | Integration |

Proposed sprint sequence: foundation/models/admin → transactional workflows → integration/
localization → acceptance/defense. Register actual tasks/subtasks/blocks/sprints only with
real authorized access and accurate status/dates. Student must register KBTU email, verify
it, obtain team-lead rights, clarify exact-five/solo and late-submission rules, and enter
real names/positions in the instructor spreadsheet. These steps remain manual.
