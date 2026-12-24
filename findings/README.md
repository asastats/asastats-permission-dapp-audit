# Findings

Thirteen, found on 2026-12-24 in Permission dApp `3647489997`, permission-dapp
[`bbc5204`](https://github.com/asastats/permission-dapp/commit/bbc5204). **Twelve are open**; the
project accepts P13 and has fixed a part of P3. This audit offers fixes; the project decides
about them. Each file describes the weakness as it was found; its first lines say what became
of it.

| id | severity | title | the fix is in | tried |
|---|---|---|---|---|
| [P1](P1-votes-not-pinned.md) | **Medium** | Nothing ties the votes on chain to the DAO's decisions | scripts, and how updates of seats are published | the numbers |
| [P2](P2-updater-never-repairs.md) | **Medium** | A wrong permission stays for good | scripts | yes |
| [P3](P3-one-error-ends-the-cycle.md) | Low | One error stops the updates for everybody | scripts; the website's part is fixed | all but the alerts |
| [P4](P4-delete.md) | Low | The creator can delete the application | contract | yes |
| [P5](P5-creator-unchecked.md) | Low | Nothing checks what the creator writes, and the creator is one key | contract; keys | the check |
| [P6](P6-node-is-believed.md) | Low | The scripts believe whatever the node says | scripts | yes |
| [P7](P7-readme-mainnet.md) | Low | The README's Testnet command creates a Mainnet application | scripts, README | no |
| [P8](P8-fifteen-documents.md) | Low | The scripts drop a seat's sixteenth document | scripts | yes |
| [P9](P9-website-loads-writers-key.md) | Low | The website's processes load the writer's words | website, server | no |
| [P10](P10-large-permission.md) | Low | A very large permission keeps a person from signing in | website | no |
| [P11](P11-votes-stay-on-website.md) | Info | A seat that loses its votes keeps them on the website | website | no |
| [P12](P12-small-things.md) | Info | Small things | scripts, docs, CI | no |
| [P13](P13-retired-key.md) | Low | The creator's old key still signs for another account; accepted | one transaction | no |

High means it defeats a safeguard the DAO relies on. Medium means a safeguard is weaker than
stated. Low needs a privileged key, or is a problem somebody can repair.

**Tried** means the fix was written on a copy and run there. The finding's check then reads
`FIXED` and its `weakness` attacks fail, as they should. One run of the corrected service over
Mainnet's real boxes wanted to write nothing. Of the project's 218 unit tests, 26 describe
what these fixes change and would have to follow.
