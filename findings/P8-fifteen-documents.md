# P8: The scripts drop a seat's sixteenth document

**Low** · fixed · `dapp/helpers.py:50` `_docs_positions_offset_and_length_pairs` · checks:
`verify.py`, `verify-chain.py`, attack `test_refused_P8_*`

> **Status 2026-12-24: fixed,** [`2cdb794`](https://github.com/asastats/permission-dapp/commit/2cdb794). The scripts read every document. What limits a seat now
> is the contract's check ([P5](P5-creator-unchecked.md)): 40 documents fit in one call.

## What
`deserialize_values_data` reads at most 15 documents from a box: `range(30)`, two numbers for
each. The contract has no such limit. The sixteenth and later ones vanish without an error.

- **The service** then wants to write the box without them. The contract refuses, because the
  writer can't change documents, and that error stops the updates for everybody
  ([P3](P3-one-error-ends-the-cycle.md)).
- **The creator's scripts** use the same functions, and the contract doesn't refuse the
  creator. The seat would lose votes.

It hasn't happened: the largest seat has 9 documents, of 11 since 2021.

## Fix
`for index in range(docs_data_size // 9 * 2)`, without the `if`. *Tried*: the attack fails.
Add a unit test with 16 documents.
