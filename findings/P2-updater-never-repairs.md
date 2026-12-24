# P2: A wrong permission stays for good

**Medium** · fixed · `dapp/network.py:200`
`check_and_update_changed_subscriptions_and_staking` · checks: `verify.py`, attacks
`test_refused_P2_*`

> **Status 2026-12-24: fixed,** [`2cdb794`](https://github.com/asastats/permission-dapp/commit/2cdb794). The service works out the whole box and repairs any
> difference in its next cycle, also under the same key. If the amounts were right it reports it
> as an error, because that means a bug or a stolen key.

## What
The service that keeps the boxes up to date compares two numbers of each: the amount
subscribed and the amount staked. If both are right it leaves the box alone, whatever
permission stands beside them. So it never corrects

- a permission that nothing pays for;
- a permission that isn't the one the tier gives;
- the old permission, after the project changes what a tier gives but not its price.

In the attack, a stolen writer's key gives the highest permission to a friend and to a
governor. The project compiles another writer in, which is the only way to take the stolen
key's power away. The service runs three more times. Both keep the permission.

## Why it matters
Replacing the writer looks like a repair, but it only prevents new damage. Nothing reports
what the old key left behind. A box whose numbers are too large does more: it ends every
cycle, also under the new writer ([P3](P3-one-error-ends-the-cycle.md)).

Votes are not affected, because the writer can't change them. And no box is wrong today:
each permission is the sum of its parts, and the subscriptions are the ones on Subtopia
([verify-chain.py](../verification/verify-chain.py)).

## Fix
Work out what the box should hold, from its documents, the subscriptions and the staking.
Compare all of it, and write it if anything differs. Report a permission that had to be
corrected while its amounts were right: it means a bug or a stolen key.

*Tried*: both attacks fail.
