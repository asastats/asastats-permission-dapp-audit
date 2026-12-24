# P9: The website's processes load the writer's words

**Low** · fixed; one user for both is accepted · website,
`core/permission_providers/permissiondapp.py:44` `_mainnet_algod_client` · checks: `verify.py`, `test_web.py`

> **Status 2026-12-24: fixed in the website,** [`87a6f16`](https://github.com/asastats/frontend/commit/87a6f16). It uses its own setting for the node and
> doesn't read the dApp's `.env` when somebody signs in. The website and the service still run as
> the same user, which the project accepts: whoever can read files as that user can still get the
> writer's words. The service now takes back what such a key would give
> ([P2](P2-updater-never-repairs.md)).

## What
To read a box, the website needs the address of a node. It asks the dApp's
`environment_variables()`, which loads the dApp's whole `.env` into the process and returns
all of it. The words of the writer are in there, and the creator's too if they are in the
file. So each web process holds them from the first time somebody signs in.

Signing people in never writes a box.

## Why it matters
Whoever gets the environment of a web process, through a debug page or a hole in any library,
gets the writer's key. It gives free permissions, which stay ([P2](P2-updater-never-repairs.md)),
and can stop the updates ([P3](P3-one-error-ends-the-cycle.md)). It can't change votes.

## Fix
- In the website, use `settings.ALGOD_TOKEN` and `settings.ALGOD_URL`. The function already
  does when the dApp's `.env` has no address.
- Run the service as a user of its own, with the writer's words in a file that only this user
  can read. In the project's deploy files the website and the service are the same user,
  `webapp_user`, so the first step alone keeps the words out of the memory but not out of
  reach.
