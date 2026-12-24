# ASA Stats Permission dApp: security audit

**Target** `dapp/contract.py` and the scripts beside it, permission-dapp
[`bbc5204`](https://github.com/asastats/permission-dapp/commit/bbc5204); how the website
reads the boxes and runs the service, frontend
[`33ec405`](https://github.com/asastats/frontend/commit/33ec405)
**Deployed** mainnet `3647489997` · testnet `750094865`
**Date** 2026-12-24
**Method** AI review, with attacks run on the compiled program. See [DISCLAIMER.md](DISCLAIMER.md)

## 1. Verdict

**The contract does what it says.** Without the creator's or the writer's key, no way was
found to change, add or remove a box. With the writer's key, the one on a server, none was
found to change votes or the documents they come from. That rule is new, from the day of this
audit, and it's the one that matters most.

**What needs work is around the contract:**

1. Nothing checks the way from the DAO's decisions to the votes on chain. This audit did, as
   far as the public pages allow, and found no wrong vote ([P1](findings/P1-votes-not-pinned.md)).
2. The service that keeps permissions up to date doesn't repair a wrong one
   ([P2](findings/P2-updater-never-repairs.md)), and one error stops it for everybody, some
   errors until it's restarted ([P3](findings/P3-one-error-ends-the-cycle.md)).

**The creator is still trusted.** It decides who has how many votes, and it can replace or
delete the program. All of that shows on chain, but only afterwards.

**One key has a second life.** The creator's old key still signs for the account that manages
the subscriptions. The project knows and accepts that ([P13](findings/P13-retired-key.md)).

### What to do, in this order

| | do | for |
|---|---|---|
| 1 | Repair the service: compare whole boxes, survive an error, tell somebody | P2, P3, P8 |
| 2 | Before the next update of seats: a fixed number for each document, the file and its hash published first, a check for governors, and a tested way to add a document | P1 |
| 3 | With the next update of the program: no delete, a check of the creator's texts too, and a comparison with the repository's bytes before signing | P4, P5, P6 |
| 4 | A multisig as the creator | P5 |
| 5 | The website: its own setting for the node, and a limit for large permissions | P9, P10 |
| 6 | Keep the creator's old words like those of any key in use, or rekey `Z7KW6BNV…` | P13 |
| 7 | A review by a person who knows Algorand | [§6](#6-not-verified) |

## 2. What it is

One box for each address, with a base64 text that holds numbers:

```
 votes │ permission │ subscription        │ staking             │ documents
       │            │ amount, permission  │ amount, permission  │ amount, number; for each one
 ──────┼────────────┴─────────────────────┴─────────────────────┼──────────────────────────────
creator│            the writer may change these                 │ creator
```

`votes` is the sum of the documents, cut to a whole number. `permission` is the documents, the
subscription and the staking together. Permission opens the website's paid features; votes
count in the [Voting dApp](https://github.com/asastats/voting-dapp), which reads them with
`votes_of`.

A service on the project's server signs as the writer. Every 29 seconds it compares the boxes
with the subscriptions on Subtopia. Staking is switched off.

On 2026-12-24 there are 144 boxes. 139 of them are seats, with 119,526,323 votes; five belong
to subscribers, and one subscription is active.

## 3. Who can do what

| method | who | guards |
|---|---|---|
| creation | anyone, once | becomes the creator; the writer is compiled in |
| `write_box` | creator | the name is 32 bytes; nothing about the text ([P5](findings/P5-creator-unchecked.md)) |
| `write_box` | writer | also: votes and documents stay as they are in the box, and a new box has none |
| `delete_box` | creator | the name is 32 bytes |
| `votes_of` | anyone | only reads |
| update | creator | none other |
| delete | creator | none other ([P4](findings/P4-delete.md)) |

Derived from the syntax tree by [verify.py](verification/verify.py).

**What each key could do if stolen**

| key | votes | permission | money |
|---|---|---|---|
| the writer's, on a server | nothing | give or take any, and stop the updates. What it wrote stays after the key is replaced ([P2](findings/P2-updater-never-repairs.md)) | can lock the application's 8 spare ALGO in new boxes, not take them |
| the creator's | anything | anything | the application's ALGO, through an update |
| the creator's old one | nothing | can make subscriptions free, or close them to new subscribers | what subscribers pay, until the project moves it on, and the older application's ALGO ([P13](findings/P13-retired-key.md)) |
| Subtopia's | nothing | decides who has a subscription | what subscribers pay, until the project takes it out: it can replace the program that holds it |

Whoever runs the service's node also decides who has a subscription, and how high a fee the
writer pays ([P6](findings/P6-node-is-believed.md)).

## 4. Findings

| id | severity | title | status |
|---|---|---|---|
| [P1](findings/P1-votes-not-pinned.md) | **Medium** | Nothing ties the votes on chain to the DAO's decisions | open |
| [P2](findings/P2-updater-never-repairs.md) | **Medium** | A wrong permission stays for good | open |
| [P3](findings/P3-one-error-ends-the-cycle.md) | Low | One error stops the updates for everybody | open |
| [P4](findings/P4-delete.md) | Low | The creator can delete the application | open |
| [P5](findings/P5-creator-unchecked.md) | Low | Nothing checks what the creator writes, and the creator is one key | open |
| [P6](findings/P6-node-is-believed.md) | Low | The scripts believe whatever the node says | open |
| [P7](findings/P7-readme-mainnet.md) | Low | The README's Testnet command creates a Mainnet application | open |
| [P8](findings/P8-fifteen-documents.md) | Low | The scripts drop a seat's sixteenth document | open |
| [P9](findings/P9-website-loads-writers-key.md) | Low | The website's processes load the writer's words | open |
| [P10](findings/P10-large-permission.md) | Low | A very large permission keeps a person from signing in | open |
| [P11](findings/P11-votes-stay-on-website.md) | Info | A seat that loses its votes keeps them on the website | open |
| [P12](findings/P12-small-things.md) | Info | Small things | open |
| [P13](findings/P13-retired-key.md) | Low | The creator's old key still signs for another account | accepted |

High means it defeats a safeguard the DAO relies on. Medium means a safeguard is weaker than
stated. Low needs a privileged key, or is a problem somebody can repair.

## 5. What held

Each was attacked or proven, not read:

- **The deployed program is the audited one**, on both networks. Three updates were made on
  mainnet, all by the creator. [verify-chain.py](verification/verify-chain.py)
- **The boxes are what was written.** Repeating all 252 writes gives today's boxes, byte for
  byte. The creator made every one of them, and no seat's votes or documents changed after
  they were first written.
- **Every vote has a document.** In each box, votes are the whole part of the documents' sum.
- **The writer's rule holds** for 1,500 generated texts, honest, forged and damaged, compared
  with a second statement of the rule. [properties.py](verification/properties.py)
- **Nor is there a way around it.** Refused: line breaks at every place of the text, bad
  base64, lengths that lie, names that aren't an address, votes in a new box, another
  application in between, a group with the creator, and an old reading that would undo the
  creator's change. [attacks.py](verification/attacks.py)
- **The real application answers the same.** In simulations on Mainnet, `votes_of` gives the
  votes of all 144 boxes, and ten calls that must fail do.
- **It can't send anything.** The program has no inner transaction.
- **Every call fits its budget**: at most 124 of 700, also for the largest text that one
  transaction can carry, 162 documents.
- **The subscriptions are right.** The boxes have the ones that Subtopia has, and no others.
- **The unit tests catch 21 of 26 deliberate breaks** of the contract. The attacks catch 24.
  The other two make no difference to a real box.

The project's own suite passes: 218 unit tests, and 38 on a private node.
[Tealer](tools/tealer.md) reports nothing but false positives and the creator's update and
delete, which are real.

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
- **The website** beyond P3 and P9 to P11, and the permission it gives for holding ASASTATS,
  which is not in the boxes.
- **The project's four testnet tests** weren't run, because they sign and send.
- **Review by a person who knows Algorand.** There has been none.
