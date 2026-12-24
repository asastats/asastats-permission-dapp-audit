# P13: The creator's old key still signs for another account

**Low** · accepted by the project · keys, not code · check: `verify-chain.py`

## What
On 2026-12-24 the creator, `V425B2DA…`, was rekeyed, because its key had been on a web server
(by the project's account). But a rekey changes one account, and what it names is a public key.

Another account of the project, `Z7KW6BNV…`, was rekeyed to `V425B2DA…` on 2026-06-04. That
still means the old key, and the new one can't sign for it. In simulations on Mainnet, the old
key can

- take out what subscribers pay, from Subtopia's application `2685642355`;
- set a tier's price to 0, close a tier to new subscribers, or create a discount, which stopped
  the updates until [P3](P3-one-error-ends-the-cycle.md) was fixed;
- replace the older Permission dApp, `2685515413`, which has 30 ALGO;
- spend the account's own 20 ALGO.

No other account is left on that key. Votes are not affected.

## Why it matters
The key looked retired. If its words had been thrown away, the project would have lost this
account, and then 4,084,500 ASASTATS of payments waited there to be taken out. The project has
moved them to an account with another key since.

The other danger is a copy from the time on the server. Nothing suggests that there is one.
The key has signed 271 transactions, and all fit the project's own work: calls to its
applications, taking out the payments, and transfers between its accounts. The project says
that nobody else had access to the server.

## What the project does
It keeps the key for this account, now knowing that it's in use. For that

- the old words have to be kept like those of any key in use, and never on a server again;
- payments should be moved on after they are taken out.

One transaction would end it: a rekey of `Z7KW6BNV…` to a key that was never on a server.

Before retiring any key, ask an indexer which accounts it signs for:
`/v2/accounts?auth-addr=<address>`.
