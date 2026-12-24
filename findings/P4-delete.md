# P4: The creator can delete the application

**Low** · fixed · `dapp/contract.py:49` `delete_application` · checks: `verify-chain.py`,
attack `test_refused_P4_*`

> **Status 2026-12-24: fixed,** [`1425dba`](https://github.com/asastats/permission-dapp/commit/1425dba), on mainnet since round 68194429. The contract has no
> `delete_application`, and the real application refuses the call from its creator too.

## What
One transaction from the creator ends the application. In a simulation on Mainnet it's
accepted. Then

- **no seat can vote.** The Voting dApp asks this application for the votes. It got the ID
  when it was created, and no method changes it;
- **15 ALGO are lost.** They stay in an account that nobody can sign for.

The record isn't lost: a node still returns the boxes, so a new application could be filled
from them. But the Voting dApp would have to be updated or replaced as well.

Nothing in the project deletes it, except its tests.

## Why it matters
One mistaken call is enough, and it can't be undone. The Voting dApp had the same weakness,
and its project fixed it by taking the method out
([V7](https://github.com/asastats/asastats-voting-dapp-audit/blob/main/findings/V7-delete.md)).

## Fix
Take `delete_application` out here too. Updates can stay: they keep the application's ID and
its boxes. An update could bring the method back, so this protects from a mistake, not from
a stolen key.

*Tried*: the program compiles, refuses the call, and does the rest as before.
