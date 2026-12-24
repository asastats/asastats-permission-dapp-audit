# P13: The creator's retired key still signs for another account

**Medium** · open · keys, not code · check: `verify-chain.py`

## What
On 2026-12-24 the creator, `V425B2DA…`, was rekeyed, because its key had been on a web server
(by the project's account). But a rekey changes one account, and what it names is a public key.

Another account of the project, `Z7KW6BNV…`, was rekeyed to `V425B2DA…` on 2026-06-04. That
still means the key that was retired, and the new one can't sign for it. In simulations on
Mainnet, the retired key can

- take out what subscribers have paid: 4,084,500 ASASTATS, in Subtopia's application
  `2685642355`;
- set a tier's price to 0, close a tier to new subscribers, or create a discount, which stops
  the updates ([P3](P3-one-error-ends-the-cycle.md));
- replace the older Permission dApp, `2685515413`, which has 30 ALGO;
- spend the account's own 20 ALGO.

No other account is left on that key. Nothing suggests that somebody has used it: the account
last sent a transaction on 2026-06-24.

## Why it matters
The key looks retired, so there are two ways to lose.

- **Somebody has a copy** from the time it was on the server. Then they have all of the above.
- **The project throws its words away.** Then it can't take the payments out any more, nor
  manage the tiers. Only Subtopia could help, because it can replace those programs.

Votes are not affected.

## Fix
1. Keep the old words until this is done.
2. Sign one transaction with them that rekeys `Z7KW6BNV…` to a key that was never on a server.
3. Look the account up on a node. Once its `auth-addr` is the new key, destroy the old words.

Before retiring any key, ask an indexer which accounts it signs for:
`/v2/accounts?auth-addr=<address>`.
