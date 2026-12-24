# P3: One error stops the updates for everybody

**Low** · fixed · `dapp/foundation.py:267`
`check_and_update_permission_dapp_boxes`, `dapp/network.py`; website,
`core/permission_providers/updater.py:23` `_refresh_permissions` · checks: `verify.py`,
`verify-chain.py`, `test_web.py`, attacks `test_refused_P3_*`

> **Status 2026-12-24: fixed.** An error can't hang the loop, since
> [`5ab42d3`](https://github.com/asastats/frontend/commit/5ab42d3). Since [`2cdb794`](https://github.com/asastats/permission-dapp/commit/2cdb794) the service skips a discount, takes away before it
> gives, and goes on to the next address after an error; it names those that failed at the end.
> Alerts, after repeated failures and when the ALGO is enough for fewer than 50 new boxes, are set
> up on the project's server by its account; they weren't inspected.

## What
The service goes through everybody in one run: new subscribers, new stakers, then changes.
Any error ends the run. The website's loop logs it, starts again after 29 seconds and meets
the same error.

**Some errors hang the loop.** Each run is in a second process, which sends its error to the
first. Many of the Algorand SDK's errors can't be rebuilt there: their classes take no
arguments, and the copy is made with one. Then the first process waits forever. Its log says
nothing; the only trace is a `TypeError` on the error output. Only a restart helps, even if
the cause is gone by then. The project's unit restarts the service every 20 hours.

Either way the process stays alive, so whoever checks only that sees nothing wrong.

Meanwhile new subscribers don't get what they paid for. Expired subscriptions keep working,
because taking them away comes last.

| what stops it | who can cause it |
|---|---|
| **a discount on Subtopia.** It's kept in one more box of the tier, named `b_d`, and the service reads every box's name as an address. This one hangs the loop | the project, with a promotion. In a simulation on Mainnet, creating one is accepted from its account and refused from a stranger |
| **no ALGO for one new box**, 0.0409 | new subscribers. There is enough for 196, and no warning before it ends |
| **a box whose sum doesn't fit in 8 bytes** | the writer's key. A new writer doesn't help ([P2](P2-updater-never-repairs.md)) |
| **a 16th document** in somebody's box | an update of seats ([P8](P8-fifteen-documents.md)) |
| **one transaction that fails** | anything |

## Why it matters
It hits paying subscribers, and nobody is told. It's Low because votes are not affected and
each cause can be repaired. Anybody can send the ALGO.

## Fix
- **In the website, catch the error in `_refresh_permissions`** and log it there, in the
  second process. This comes first: the others don't save the loop from an error that nobody
  thought of.
- Skip a box whose name isn't 32 bytes.
- Take away first. It needs no ALGO: the box is already paid for.
- Go on to the next address after an error. When all are done, raise an error that names
  those that failed.
- Alert somebody after a few failed runs in a row, and when the application has ALGO for
  fewer than, say, 50 boxes.

*Tried*, except the alerts: the attacks fail, and the loop goes on after a discount.
