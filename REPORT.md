# ASA Stats Permission dApp: security audit

**Target** `dapp/contract.py` and the scripts beside it, permission-dapp
[`1425dba`](https://github.com/asastats/permission-dapp/commit/1425dba); how the website
reads the boxes and runs the service, frontend
[`87a6f16`](https://github.com/asastats/frontend/commit/87a6f16)
**Deployed** mainnet `3647489997` · testnet `750094865`
**Dates** 2026-12-24, first audit, of permission-dapp
[`bbc5204`](https://github.com/asastats/permission-dapp/commit/bbc5204) and frontend
[`5ab42d3`](https://github.com/asastats/frontend/commit/5ab42d3) · the same day, the fixes
and the new program checked
**Method** AI review, with attacks run on the compiled program. See [DISCLAIMER.md](DISCLAIMER.md)

## 1. Verdict

**The contract does what it says.** Without the creator's or the writer's key, no way was
found to change, add or remove a box. With the writer's key, the one on a server, none was
found to change votes or the documents they come from. And nobody, the creator neither, can
write votes that aren't the sum of their documents, or delete the application.

**What was weak around the contract is fixed:**

1. The way from the DAO's decisions to the votes on chain can be checked now: each document has
   its number for good, and governors have a check they can run. This audit compared the chain
   with the public pages as far as they allow and found no wrong vote
   ([P1](findings/P1-votes-not-pinned.md)).
2. The service that keeps permissions up to date repairs a wrong one and reports it
   ([P2](findings/P2-updater-never-repairs.md)), and one error doesn't stop it for the others
   ([P3](findings/P3-one-error-ends-the-cycle.md)).

**The creator is still trusted.** It decides who has how many votes, and it can replace the
program. All of that shows on chain, but only afterwards.

**One key has a second life.** The creator's old key still signs for the account that manages
the subscriptions. The project knows and accepts that ([P13](findings/P13-retired-key.md)).

### What to do

| | do | state |
|---|---|---|
| 1 | Repair the service: compare whole boxes, survive an error, tell somebody | done; the alerts by the project's account (P2, P3, P8) |
| 2 | A fixed number for each document, a check for governors, a tested way to add a document | done (P1) |
| 3 | In the program: no delete, and a check of the creator's texts too; a comparison with the repository's bytes before signing | done (P4, P5, P6) |
| 4 | The website: its own setting for the node, and a limit for large permissions | done (P9, P10) |
| 5 | With each update of seats: publish the file and its hash first | up to the project, each time (P1) |
| 6 | A multisig as the creator | not planned (P5) |
| 7 | Keep the creator's old words like those of any key in use, or rekey `Z7KW6BNV…` | accepted; it keeps them (P13) |
| 8 | A review by a person who knows Algorand | open, [§6](#6-not-verified) |

## 2. What it is

One box for each address, with a base64 text that holds numbers:

```
 votes │ permission │ subscription        │ staking             │ documents
       │            │ amount, permission  │ amount, permission  │ amount, number; for each one
 ──────┼────────────┴─────────────────────┴─────────────────────┼──────────────────────────────
creator│            the writer may change these                 │ creator
```

`votes` is the sum of the documents, cut to a whole number; the contract refuses anything else. `permission` is the documents, the
subscription and the staking together. Permission opens the website's paid features; votes
count in the [Voting dApp](https://github.com/asastats/voting-dapp), which reads them with
`votes_of`.

A service on the project's server signs as the writer. Every 29 seconds it compares the boxes
with the subscriptions on Subtopia. Staking is switched off.

On 2026-12-24 there are 140 boxes. 139 of them are seats, with 119,526,323 votes; one belongs
to a subscriber.

## 3. Who can do what

| method | who | guards |
|---|---|---|
| creation | anyone, once | becomes the creator; the writer is compiled in |
| `write_box` | creator | the name is 32 bytes; the text is six numbers and whole documents, and its votes are their sum |
| `write_box` | writer | also: votes and documents stay as they are in the box, and a new box has none |
| `delete_box` | creator | the name is 32 bytes |
| `votes_of` | anyone | only reads |
| update | creator | none other |
| delete | nobody | the program has no such call ([P4](findings/P4-delete.md)) |

Derived from the syntax tree by [verify.py](verification/verify.py).

**What each key could do if stolen**

| key | votes | permission | money |
|---|---|---|---|
| the writer's, on a server | nothing | give or take any, until the service's next cycle takes it back and reports it ([P2](findings/P2-updater-never-repairs.md)) | can lock the application's 8 spare ALGO in new boxes, not take them |
| the creator's | anything, with documents that explain it, or through an update | anything | the application's ALGO, through an update |
| the creator's old one | nothing | can make subscriptions free, or close them to new subscribers | what subscribers pay, until the project moves it on, and the older application's ALGO ([P13](findings/P13-retired-key.md)) |
| Subtopia's | nothing | decides who has a subscription | what subscribers pay, until the project takes it out: it can replace the program that holds it |

Whoever runs the service's node also decides who has a subscription
([P6](findings/P6-node-is-believed.md)). By the project's account that's the project.

## 4. Findings

| id | severity | title | status |
|---|---|---|---|
| [P1](findings/P1-votes-not-pinned.md) | **Medium** | Nothing ties the votes on chain to the DAO's decisions | fixed; publishing each update is up to the project |
| [P2](findings/P2-updater-never-repairs.md) | **Medium** | A wrong permission stays for good | fixed |
| [P3](findings/P3-one-error-ends-the-cycle.md) | Low | One error stops the updates for everybody | fixed |
| [P4](findings/P4-delete.md) | Low | The creator can delete the application | fixed |
| [P5](findings/P5-creator-unchecked.md) | Low | Nothing checks what the creator writes, and the creator is one key | fixed; one key accepted |
| [P6](findings/P6-node-is-believed.md) | Low | The scripts believe whatever the node says | fixed |
| [P7](findings/P7-readme-mainnet.md) | Low | The README's Testnet command creates a Mainnet application | fixed |
| [P8](findings/P8-fifteen-documents.md) | Low | The scripts drop a seat's sixteenth document | fixed |
| [P9](findings/P9-website-loads-writers-key.md) | Low | The website's processes load the writer's words | fixed; one user for both accepted |
| [P10](findings/P10-large-permission.md) | Low | A very large permission keeps a person from signing in | fixed |
| [P11](findings/P11-votes-stay-on-website.md) | Info | A seat that loses its votes keeps them on the website | side effect fixed, the rest by design |
| [P12](findings/P12-small-things.md) | Info | Small things | fixed; four amounts stay |
| [P13](findings/P13-retired-key.md) | Low | The creator's old key still signs for another account | accepted |

High means it defeats a safeguard the DAO relies on. Medium means a safeguard is weaker than
stated. Low needs a privileged key, or is a problem somebody can repair.

## 5. What held

Each was attacked or proven, not read:

- **The deployed program is the audited one**, on both networks. Four updates were made on
  mainnet, all by the creator. [verify-chain.py](verification/verify-chain.py)
- **The boxes are what was written.** Repeating all 252 writes and 4 deletions gives today's boxes,
  byte for byte. The creator made every one of them, and no seat's votes or documents changed after
  they were first written.
- **Every vote has a document.** In each box, votes are the whole part of the documents' sum,
  and the contract keeps it that way.
- **The rules hold** for generated texts, honest, forged and damaged, compared with a second
  statement of them: 1,500 from the writer and 1,000 from the creator. [properties.py](verification/properties.py)
- **Nor is there a way around it.** Refused: line breaks at every place of the text, bad
  base64, lengths that lie, names that aren't an address, votes in a new box, another
  application in between, a group with the creator, and an old reading that would undo the
  creator's change. [attacks.py](verification/attacks.py)
- **The real application answers the same.** In simulations on Mainnet, `votes_of` gives the
  votes of all 140 boxes, and twelve calls that must fail do.
- **It can't send anything.** The program has no inner transaction.
- **Every call fits its budget** of 700: the largest seat today, with 9 documents, costs the
  writer 276. With 40 documents it's 671, and a seat with more can't be written in one call.
- **The subscriptions are right.** The boxes have the ones that Subtopia has, and no others.
- **The unit tests catch all 34 deliberate breaks** of the contract; before the fixes they
  caught 21 of 26. The attacks catch 32. Of the other two one makes no difference on chain, and
  one needs a box with wrong votes, which this program lets nobody write.
- **The fixes work.** Each attack that showed a weakness fails now, and still succeeds on the
  code before the fix.

The project's own suite passes: 307 unit tests, and 34 on a private node.
[Tealer](tools/tealer.md) reports nothing but false positives and the creator's update, which is
real.

## 6. Not verified

- **Whose address is whose.** The DAO's pages give the address for 54 of 206 amounts. That the
  others belong to the right governors, and that the nine merged accounts are the same people,
  is the project's word.
- **The amounts of the open letter and update 6**, 39,580,979 votes: the pages don't give them
  for each seat.
- **Which machine holds which key.** The chain shows that the keys differ. That only the
  writer's is on a server, and that nobody else had access to it, is the project's word; none
  was inspected.
- **Subtopia.** Its programs were only asked what [P3](findings/P3-one-error-ends-the-cycle.md)
  and [P13](findings/P13-retired-key.md) depend on. It can replace them at any time.
- **Staking.** The code for it is switched off and wasn't tried.
- **The alerts** about the service, and which node it asks: the project's word.
- **The website** beyond P3 and P9 to P11, and the permission it gives for holding ASASTATS,
  which is not in the boxes.
- **The project's four testnet tests** weren't run, because they sign and send.
- **Review by a person who knows Algorand.** There has been none.
