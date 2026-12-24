# Findings

Thirteen, found on 2026-12-24 in Permission dApp `3647489997`, permission-dapp
[`bbc5204`](https://github.com/asastats/permission-dapp/commit/bbc5204). **Twelve are fixed since the same day**, some of them
except for a part that the project accepts; it accepts [P13](P13-retired-key.md) as a whole. Each
file describes the weakness as it was found, with the lines of that commit; its first lines say
what became of it.

| id | severity | title | status | fixed in |
|---|---|---|---|---|
| [P1](P1-votes-not-pinned.md) | **Medium** | Nothing ties the votes on chain to the DAO's decisions | fixed; publishing each update is up to the project | scripts |
| [P2](P2-updater-never-repairs.md) | **Medium** | A wrong permission stays for good | fixed | scripts |
| [P3](P3-one-error-ends-the-cycle.md) | Low | One error stops the updates for everybody | fixed | scripts, website |
| [P4](P4-delete.md) | Low | The creator can delete the application | fixed | contract |
| [P5](P5-creator-unchecked.md) | Low | Nothing checks what the creator writes, and the creator is one key | fixed; one key accepted | contract |
| [P6](P6-node-is-believed.md) | Low | The scripts believe whatever the node says | fixed | scripts |
| [P7](P7-readme-mainnet.md) | Low | The README's Testnet command creates a Mainnet application | fixed | scripts, README |
| [P8](P8-fifteen-documents.md) | Low | The scripts drop a seat's sixteenth document | fixed | scripts |
| [P9](P9-website-loads-writers-key.md) | Low | The website's processes load the writer's words | fixed; one user for both accepted | website |
| [P10](P10-large-permission.md) | Low | A very large permission keeps a person from signing in | fixed | website |
| [P11](P11-votes-stay-on-website.md) | Info | A seat that loses its votes keeps them on the website | side effect fixed, the rest by design | website |
| [P12](P12-small-things.md) | Info | Small things | fixed; four amounts stay | scripts, docs, CI |
| [P13](P13-retired-key.md) | Low | The creator's old key still signs for another account | accepted | |

High means it defeats a safeguard the DAO relies on. Medium means a safeguard is weaker than
stated. Low needs a privileged key, or is a problem somebody can repair.

**How the fixes were checked.** The attacks that showed the weaknesses were turned round and are
named `refused` now. Each fails on the code before the fix and passes on the code after it.
"Tried" in a finding's text is about a draft made during the audit, not about the project's code.
