# P12: Small things

**Info** · fixed; four amounts stay as they are · checks: `verify.py`, `verify-chain.py`,
`mutate.py`

> **Status 2026-12-24: fixed,** [`2cdb794`](https://github.com/asastats/permission-dapp/commit/2cdb794), [`1425dba`](https://github.com/asastats/permission-dapp/commit/1425dba) and, for the Voting dApp,
> [`054c58a`](https://github.com/asastats/voting-dapp/commit/054c58a). CI compiles the contract, the Voting
> dApp is tested with today's program, the docs are right, the four boxes are deleted, and the unit
> tests catch every break that [mutate.py](../verification/mutate.py) makes now. The four amounts
> that are 0.000001 too low stay: no votes change, and correcting them would take the creator's key.
> Later documents are rounded.

- **CI never compiles the contract.** The TEAL and the ARC-56 file could stop matching the
  source, and nobody would see it. They match today. The Voting dApp's CI has the step to
  copy.
- **The Voting dApp is tested with an older copy of this program**, from before the writer.
  `votes_of` is the same in both, so nothing is wrong today.
- **`docs/about.rst` describes the older application**: it links `2685515413` and says PyTeal.
- **Four boxes hold only zeros.** Their subscriptions ended. Each locks 0.0409 ALGO, and only
  the creator can delete them.
- **Four of 206 amounts lose their last digit**, 0.000001, because `int(value * 1_000_000)`
  cuts. `round` keeps them all. No seat's votes change.
- **The unit tests miss five of 26 deliberate breaks** of the contract. Two of those make no
  difference to a real box. Three do: no check for a text that can't be decoded, a limit that
  is one too low, and votes compared without their highest byte. The library behind the tests
  decodes base64 with Python, which accepts texts that the AVM refuses.
  [attacks.py](../verification/attacks.py) catches the three.
