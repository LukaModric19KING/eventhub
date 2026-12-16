# Study and defense notes

This is a reference implementation with assistance, not evidence of unaided authorship.
Follow instructor disclosure rules and obtain permission for individual/late work.

1. Trace manage.py → conf → environment/base; explain the custom auth model label.
2. Explain why email normalizes before uniqueness checks and password hashing uses the manager.
3. Draw the seven-model/five-app diagram; explain PROTECT, CASCADE, Event–Topic M2M and the review uniqueness rule.
4. Demonstrate owner/other/staff requests; locate both custom permission methods and explicit object checks.
5. Explain how a transaction and PostgreSQL venue/event locks prevent last-seat overselling.
6. Explain why expired pending holds do not count even when beat is stopped.
7. Demonstrate that a closure blocks publishing/booking and cancellation releases reservations.
8. Show JWT header flow without exposing tokens; explain access vs refresh and verified user preference.
9. Explain Redis Lua atomic rate limiting and one-time token consumption; contrast TTL with task schedules.
10. Explain middleware vs DRF JWT timing and why each request must reset the locale.
11. Show actual worker and beat: on-demand notification, periodic expiry, review digest.
12. Explain on_commit, post-commit queue failure and at-least-once email delivery limitations.
13. Modify a business test, predict its result and rerun it on a disposable DB.

Do not claim team contributions, Actarum actions or instructor approval without real evidence.

Final-specific preparation: [new features and code questions in Russian](final-defense-ru.md),
[English script](final-script-en.md), [step-by-step demo](final-demo.md),
[rubric and evidence](final-requirements.md).
