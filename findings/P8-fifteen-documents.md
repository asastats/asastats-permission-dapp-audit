# P8: The scripts drop a seat's sixteenth document

**Low** · open · `dapp/helpers.py:50` `_docs_positions_offset_and_length_pairs` · checks:
`verify.py`, `verify-chain.py`, attack `test_weakness_P8_*`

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
