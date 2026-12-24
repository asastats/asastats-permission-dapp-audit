# P9: The website's processes load the writer's words

**Low** · open · website, `core/permission_providers/permissiondapp.py:44`
`_mainnet_algod_client` · checks: `verify.py`, `test_web.py`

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
