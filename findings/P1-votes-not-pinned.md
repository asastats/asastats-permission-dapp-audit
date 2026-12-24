# P1: Nothing ties the votes on chain to the DAO's decisions

**Medium** · fixed; publishing each update is up to the project · `dapp/DAO/`,
`dapp/configuration.py:31`, `dapp/foundation.py` · checks: `verify-votes.py`, `verify.py`

> **Status 2026-12-24: fixed in the scripts,** [`2cdb794`](https://github.com/asastats/permission-dapp/commit/2cdb794). Each document has a fixed number, with a
> unit test; today's code gives all 139 seats exactly as they are on chain. `add_document` adds a
> document to the seats there are, and first shows what it would change and the file's SHA-256.
> Governors can run the project's own `check_votes.py`, without keys or packages.
>
> What stays with the project: to publish each file and its hash before anything is written, which
> its docs now ask for. And the open letter's and update 6's amounts are still not published
> ([REPORT.md §6](../REPORT.md#6-not-verified)).

## What
A seat's votes start as a number on a public page: an open letter and nine updates in the
[DAO's discussions](https://github.com/asastats/dao-discussion/discussions). They are typed
into `dapp/DAO/*/allocations.json`, a script adds them up, and the creator's key writes
them. No step is checked against the one before it, and a governor has nothing to run that
tells whether the chain matches the decisions.

**The code and the chain have already drifted apart.** Each amount in a box has the number of
the document it comes from, and that number is the document's place in a list.
[`b394894`](https://github.com/asastats/permission-dapp/commit/b394894) took `update-5`,
which gave no seats, out of the list, and everything behind it moved up. The latest document
is 11 on chain and 10 in the code. Today's code would write only 22 of the 139 seats as they
are, and the next document would get 11, a number that is taken.

**No script can add a document.** `prepare_and_write_data`, the one that reads the files,
refuses an application that already has boxes. The next update of seats needs code that
doesn't exist yet.

## What comparing them showed
| | |
|---|---|
| boxes and files | the same 139 seats and 206 amounts; 4 are 0.000001 lower ([P12](P12-small-things.md)) |
| files and public pages | 79,945,382 of 119,526,361 votes have a published amount, and all match, to the whole votes the pages give. (Each seat's sum is cut to whole votes on chain, which makes 119,526,323.) |
| no amount for each seat published | open letter, 37,594,000 votes; update 6, 1,986,979 |
| published, not on chain | two seats, 618,034 and 500,000. Both are among the five that the project's wiki lists as waiting |
| the right address | published for 54 amounts of update 19, 8,233,523 votes. For the rest, and for the nine merged accounts (10,521,153 votes), it's the project's word |

## Why it matters
These numbers are the DAO's votes. The contract keeps the routine writer away from them, so
this path is what is left, and a mistake in it looks like any other box.

A wrong document number changes nobody's votes: they are the sum of the amounts. But it's the
only link on chain from an amount to the decision behind it.

## Fix
1. Give each document its number in `configuration.py`, next to its name, and never use one
   again. (*Tried*: all 139 seats then match the chain.) Add a unit test with the numbers.
2. With each update of seats, publish the file and its SHA-256 in the discussion before
   anything is written.
3. Give governors the check. [verify-votes.py](../verification/verify-votes.py) can be the
   start.
4. Write "add one document to the seats there are" now, and run it on testnet before the next
   update needs it.
