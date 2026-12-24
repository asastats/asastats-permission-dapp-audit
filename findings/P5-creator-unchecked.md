# P5: Nothing checks what the creator writes, and the creator is one key

**Low** · fixed; one key for the creator is accepted · `dapp/contract.py:87`
`write_box` · checks: `verify-chain.py`, attacks `test_refused_P5_*`

> **Status 2026-12-24: the check is in the contract,** [`1425dba`](https://github.com/asastats/permission-dapp/commit/1425dba), on mainnet since round 68194429.
> Nobody can write votes that aren't the whole part of the documents' sum, or a text that isn't
> six numbers and whole documents. The largest seat costs the writer 276 of 700 units, and 40
> documents fit.
>
> **The creator is still one key;** the project decided against a multisig for now. Its new key
> was never on a server, by the project's account.

## What
The writer's text is checked before it goes into a box. The creator's isn't, so the contract
accepts from the creator

- **a text nobody can read.** That seat can't vote: the Voting dApp's call fails;
- **votes that aren't the sum of the documents.** In the attack, a seat with documents for
  35 votes gets 1,000,000,000, and `votes_of` returns that.

Every change of votes takes the creator's signature, and that is **one key**. So far all 256
of its calls were signed that way, none by a multisig.

Today's boxes are all in order: votes are the whole part of the documents' sum in each
([verify-chain.py](../verification/verify-chain.py)).

## Why it matters
The creator is trusted to decide votes, and a check doesn't change that. It catches mistakes,
and it means that votes can't appear on chain without documents to explain them. One key
means that one theft, or one person, is enough for any change.

## Fix
- **Check the form of every text**, the creator's too: it decodes, it has six numbers and
  whole documents, and its votes are their sum. *Tried*: all 144 real texts pass and the
  attacks' are refused. The largest real one costs the writer 299 of the 700 units a call may
  use. There's room for 38 documents in a seat; today's largest has 9. `fill_writer` refuses
  the new program until its pattern allows a second constant, which is the safe way to fail.
- **Rekey the creator to a multisig.** Its work is rare now that the service has its own key.
  `box_writing_parameters` signs with one key, so the scripts need a multisig signer.
