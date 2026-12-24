# ASA Stats Permission dApp: security audit

An audit of the contract that holds the votes and permissions of the
[ASA Stats](https://asastats.com) DAO, and of the scripts that fill it.

**[Read the report →](REPORT.md)** · **[Findings →](findings/)** ·
**[What this is worth →](DISCLAIMER.md)**

## The short version

**No way was found for an outsider to change a box, or for the service's key to change a
vote.** That key, the writer's, is the one on a server. The contract is small and has no call
that sends anything. The program on mainnet and testnet is byte for byte what the source
compiles to, and the boxes hold exactly what was written into them since it was created.

**The weak spots are around the contract.** None is High, three are Medium:

| | | |
|---|---|---|
| [P13](findings/P13-retired-key.md) | **Medium** | The creator's key was retired, but it still signs for another account, which can take out the 4,084,500 ASASTATS that subscribers have paid |
| [P1](findings/P1-votes-not-pinned.md) | **Medium** | Nothing ties the votes on chain to the DAO's decisions, and the chain and the code already number the documents differently |
| [P2](findings/P2-updater-never-repairs.md) | **Medium** | The service never takes back a wrong permission, not even after the writer's key is replaced |

Eight more are Low and two are informational. **All thirteen are open.** Fixes are offered,
and seven were tried on a copy, wholly or in part: [findings/](findings/).

**What stays true:** the creator decides who has how many votes, and can replace the program.
That's one key ([P5](findings/P5-creator-unchecked.md)). Everybody can see its writes on
chain; the contract doesn't prevent them. Nobody with Algorand experience has reviewed this
([what it is worth](DISCLAIMER.md)).

## Check it yourself

```bash
cd verification
export PERMISSION_DAPP=/path/to/permission-dapp   # at bbc5204
python3 verify.py          # the source: access control, compile, copies that must agree
python3 verify-chain.py    # what is deployed and what the real app answers, from public nodes
python3 verify-votes.py    # the votes: the chain, the project's files, the DAO's public pages
./node.sh start
./run-attacks.sh           # 54 attacks, and generated texts against the writer's rule
python3 mutate.py          # break each rule; do the project's tests notice?
./node.sh stop
FRONTEND=/path/to/frontend ./run-web.sh   # what the website does with a box, or an error
```

It needs the packages in permission-dapp's `requirements.txt` and `hypothesis`; for the
attacks, Docker; for the last line, PostgreSQL and the frontend's packages. `verify.py` also
compares the Voting dApp and the website when `VOTING_DAPP` and `WEBSITE` say where they are.

Nothing here signs or sends on a public network. The attacks run on a throwaway private node.
What the real application would answer was asked with `simulate`, which keeps nothing.
Recorded output: [RESULTS.md](verification/RESULTS.md).

A finding's check reads `OPEN` while the weakness exists and `FIXED` once it's gone. An attack
named `weakness` *passes* while the weakness is real.

## The contract

| | |
|---|---|
| source, `dapp/contract.py` | [`bbc5204`](https://github.com/asastats/permission-dapp/commit/bbc5204) |
| compiled, PuyaPy 5.9.0 | 367 bytes, sha256 `a0d52e9b…5eca` with 32 zero bytes for the writer |
| mainnet | [`3647489997`](https://allo.info/application/3647489997) |
| testnet | `750094865` |
| read by | the Voting dApp, `3822542875` on mainnet ([its audit](https://github.com/asastats/asastats-voting-dapp-audit)), and the website, frontend [`33ec405`](https://github.com/asastats/frontend/commit/33ec405) |
