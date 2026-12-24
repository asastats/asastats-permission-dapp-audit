# Tealer 0.1.2

Run 2026-12-24 on a copy of today's approval TEAL, with two changes: `#pragma typetrack false`
removed, which this version can't parse, and 32 zero bytes in place of `TMPL_WRITER`.
`tealer detect --contracts <file>`.

| detector | paths | reading |
|---|---|---|
| `unprotected-updatable`, `unprotected-deletable` | 20 each | **false positive** |
| `is-updatable`, `is-deletable` | 22 each | the same 20, `delete_box`, and the creator's own update. That one is real ([P5](../findings/P5-creator-unchecked.md)); deleting isn't possible any more ([P4](../findings/P4-delete.md)), which `test_refused_P4_deleting_the_application` confirms |
| `rekey-to`, `missing-fee-check` | 23 each | not applicable: they are logic-signature checks, and this is an application |
| `can-close-account`, `can-close-asset`, `group-size-check` | 0 | nothing to find: the program sends nothing and reads no group |

The false positives run through `write_box` and `votes_of`. Those sit behind
`txn OnCompletion; !; assert`, which only lets NoOp through; Tealer doesn't model the
`!`. The attack `test_refused_any_other_on_completion` confirms it: even the creator can't
update or delete through a method call.
