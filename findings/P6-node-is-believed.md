# P6: The scripts believe whatever the node says

**Low** · fixed · `dapp/deploy.py:215` `update_app`, `dapp/deploy.py:63` `deploy_app`,
`dapp/network.py:547` `write_box` · checks: `verify.py`, attacks `test_refused_P6_*`

> **Status 2026-12-24: fixed,** [`2cdb794`](https://github.com/asastats/permission-dapp/commit/2cdb794). `update_app` and `deploy_app` compare the node's program
> with the ARC-56 file's and refuse to sign another. Every transaction has a fixed fee of 1,000
> microALGO. For the subscribers the service asks the project's own node, by the project's account.

## What
**The program.** `update_app` sends the source to a node, signs the program that comes back,
and then asks the same node whether the right one is deployed. A node that lies gets any
program signed. In the attack everybody may change everything afterwards, and the script
reports success. `deploy_app` doesn't ask at all.

**The fee.** `update_app` and the service's `write_box` pay what the node suggests. In the
attacks that's 5 ALGO a transaction, and the service sends one for each box it writes.

**The subscribers.** The service gives permission to whoever its node says has a
subscription.

The two programs deployed now are right: they were compared with a local compile
([verify-chain.py](../verification/verify-chain.py)).

## Why it matters
With the project's own node, this takes somebody inside it. With a public node it takes its
operator, or whoever got into it. The program is the worst case: it holds every vote.

## Fix
- Compare the node's program with the `byteCode` in the ARC-56 file, once the writer's 32
  bytes are taken out, and refuse to sign another one. Do it in both functions.
- Set the fee to 1,000 microALGO, as `create_app` and `fund_app` already do.

*Tried*, in `update_app` and `write_box`: both attacks fail.

Who has a subscription can only come from a node, so use one the project runs.
