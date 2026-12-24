# P7: The README's Testnet command creates a Mainnet application

**Low** · fixed · `README.md:37`, `dapp/deploy.py:285` · checks: `verify.py`,
`verify-chain.py`

> **Status 2026-12-24: fixed,** [`2cdb794`](https://github.com/asastats/permission-dapp/commit/2cdb794). `deploy.py` stops unless the network is named. The unused
> application `3647481242` paid its 5 ALGO back and was deleted in round 68194484.

## What
The README says: "You can deploy and initially fund the newly created application on Testnet
with: `python deploy.py`". That command runs `deploy_app(network="mainnet")` and then sends
the new application 5 ALGO. `docs/about.rst` says Mainnet, and `docs/development.rst` names
no network.

It looks as if this has cost something already. On 2026-07-23 the creator made application
`3647481242` and gave it 5 ALGO. Six minutes later it made the real one. The first has no
boxes and was never called.

## Why it matters
It takes the creator's Mainnet words in `.env`, so only the project can fall for it. But then
it spends real ALGO and signs on Mainnet while the person believes it's a test.

## Fix
Ask for the network: `python deploy.py testnet`, and stop when none is given. Correct the
README.

The 5 ALGO can be taken back. The creator updates `3647481242` to a program that closes its
account, and calls it: accepted in a simulation.
