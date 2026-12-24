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

**The audit found thirteen weak spots, most of them around the contract.** None was High, two
were Medium:

| | | | |
|---|---|---|---|
| [P1](findings/P1-votes-not-pinned.md) | **Medium** | Nothing tied the votes on chain to the DAO's decisions, and the chain and the code numbered the documents differently | fixed numbers, a check for governors, a tested way to add a document |
| [P2](findings/P2-updater-never-repairs.md) | **Medium** | The service never took back a wrong permission, not even after the writer's key was replaced | it repairs the box in its next cycle and reports it |

**Twelve are fixed since 2026-12-24**, the day of the audit, on mainnet too. The project
accepts the thirteenth, [P13](findings/P13-retired-key.md), and a few parts of others:
[findings/](findings/). Since then no votes can be written that no document explains, not even by
the creator, and nobody can delete the application.

**What stays true:** the creator decides who has how many votes, and can replace the program.
That's one key ([P5](findings/P5-creator-unchecked.md)). Everybody can see its writes on
chain; the contract doesn't prevent them. Nobody with Algorand experience has reviewed this
([what it is worth](DISCLAIMER.md)).

## Check it yourself

```bash
cd verification
export PERMISSION_DAPP=/path/to/permission-dapp   # at 1425dba
python3 verify.py          # the source: access control, compile, copies that must agree
python3 verify-chain.py    # what is deployed and what the real app answers, from public nodes
python3 verify-votes.py    # the votes: the chain, the project's files, the DAO's public pages
./node.sh start
./run-attacks.sh           # 61 attacks, and generated texts against the rules of write_box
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

A finding's check reads `OPEN` while the weakness exists and `FIXED` once it's gone. What still
reads `OPEN` is what the project accepts, and testnet's shared test key. An attack named after a
finding, such as `test_refused_P4_…`, showed the weakness before it was fixed.

To check yourself as a governor you need none of this: `python3 check_votes.py` in
permission-dapp's `dapp/` compares every box with the DAO's documents.

## The contract

| | |
|---|---|
| source, `dapp/contract.py` | [`1425dba`](https://github.com/asastats/permission-dapp/commit/1425dba); first audited at [`bbc5204`](https://github.com/asastats/permission-dapp/commit/bbc5204) |
| compiled, PuyaPy 5.9.0 | 409 bytes, sha256 `9e4928c7…b256` with 32 zero bytes for the writer |
| mainnet | [`3647489997`](https://allo.info/application/3647489997) |
| testnet | `750094865` |
| read by | the Voting dApp, `3822542875` on mainnet ([its audit](https://github.com/asastats/asastats-voting-dapp-audit)), and the website, frontend [`87a6f16`](https://github.com/asastats/frontend/commit/87a6f16) |
