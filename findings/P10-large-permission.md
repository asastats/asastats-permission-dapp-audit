# P10: A very large permission keeps a person from signing in

**Low** · open · website, `core/models.py:69`, `:430` · check: `test_web.py`

A box holds numbers up to 2⁶⁴ − 1. The website's columns hold up to 2⁶³ − 1. From 2⁶³ on,
saving the profile fails with "bigint out of range", and signing in ends with error 500.

It takes the writer's key, the creator's, or a bug: the largest real permission is
7,298,923,197,326, a million times smaller. With the writer's key somebody could shut chosen
people out, and the service wouldn't repair it ([P2](P2-updater-never-repairs.md)).

**Fix:** in `check_votes_and_permission`, use `min(permission, 2**63 - 1)`, and the same for
`votes`.
