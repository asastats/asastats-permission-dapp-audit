# Recorded output

Run 2026-12-24 against permission-dapp `bbc5204`, frontend `33ec405`, mainnet app
`3647489997` and testnet app `750094865`, with PuyaPy 5.9.0 and a private node of algod
5.0.2.

## `./verify.py`

```
Access control
  PASS  six entry points  [create_application, update_application, delete_application, write_box, delete_box, votes_of]
  PASS  three of them refuse anyone but the creator, before doing anything else  [delete_application, delete_box, update_application]
  PASS  write_box refuses anyone but the creator and the writer, before anything else
  PASS  the writer's value is checked before the box is touched
  PASS  votes_of and create_application change nothing
  PASS  the writer is a constant of the program: no method can change it
  PASS  a method with arguments runs only as NoOp
What the program can do
  PASS  no inner transaction: it can't send ALGO, assets or calls
  PASS  no global and no local state
  PASS  it reads no balance, asset or other application
  PASS  four box instructions  [box_del, box_get, box_len, box_put]
The compiled program
  PASS  a fresh compile gives the instructions of the committed TEAL
  PASS  and the hash the report names, with zeros for the writer  [367 bytes, sha256 a0d52e9b3b51f3baa57e10e5b937f9b9371d99292c7d08555494dba2d1e85eca]
  PASS  the ARC-56 file has the same program, without a writer
  PASS  the clear program is the committed one
Copies that have to agree
  PASS  the contract's 64 characters are the scripts' 48 bytes, or six numbers
  PASS  12 characters more for each document
  PASS  the Voting dApp's tally reads the same votes
  OPEN  P12 the Voting dApp is tested with an older copy of this program
Findings
  OPEN  P1 the code gives the latest document another number than the chain (11)  [10]
  OPEN  P1 the script that reads the documents refuses an app with boxes  [Some boxes are already populated!]
  OPEN  P2 the updater leaves a permission that nothing backs
  OPEN  P2 and one that isn't what the subscription gives
  OPEN  P3 a discount created on Subtopia stops every update  [WrongKeyBytesLengthError]
  OPEN  P3 one failed write ends the cycle for everybody else  [OSError]
  OPEN  P4 the application can be deleted
  OPEN  P6 update_app signs whatever program the node returns  [Updated app 3647489997 on mainnet in]
  OPEN  P6 and any fee it names  [5000000]
  OPEN  P7 the README says Testnet, the script it names creates a Mainnet application
  OPEN  P8 the scripts drop the 16th document of a seat  [15 of 16 read]
  OPEN  P9 the website asks for a node's address and gets the writer's words too
  OPEN  P12 CI doesn't compile the contract
  OPEN  P12 the docs link the older application
  OPEN  P12 amounts lose their last digit on the way to the chain  [4 of 206]
PASS 18, FAIL 0, SKIP 0, OPEN 16, FIXED 0
```

## `./verify-chain.py`

The line about one key for two roles is the Voting dApp's
[V1](https://github.com/asastats/asastats-voting-dapp-audit/blob/main/findings/V1-one-key.md).
On testnet `OPEN` is expected: one test account has both roles there.

```
mainnet: Permission dApp 3647489997
  PASS  the deployed program is the audited one, with a writer in it  [a0d52e9b3b51f3ba, writer ZVR6FD4E…]
  PASS  its clear program only approves
  PASS  the creator and the writer sign with different keys  [creator V425B2DA… signs with FAG6RGCQ…]
  FIXED one key is this app's creator and the Voting dApp's admin (V1 of that audit)
  PASS  every update was found: as many as the application counts  [3 updates in 267 calls]
  PASS  only the creator and the writer ever changed anything  [3 update of the application by the creator, 252 write by the creator]
  PASS  replaying every write gives today's boxes, byte for byte  [144]
  PASS  in every box votes are the whole part of its documents' sum  [139 seats, 119,526,323 votes]
  PASS  and permission is documents + subscription + staking
  PASS  nobody has staking values
  PASS  no seat has more than the 15 documents the scripts read (P8)  [9]
  PASS  no seat's votes or documents changed since they were first written
  PASS  largest seat fits the Voting dApp (V5 of that audit)
  PASS  its account isn't rekeyed
        its account has 15.000014 ALGO, 8.021614 not locked: 196 new boxes (P3)
  OPEN  P5 one key is enough to sign for the creator  [256 of its 256 calls]
        4 boxes hold only zeros: subscriptions that ended (P12)
  OPEN  P7 this creator has an app that was never called and has ALGO  [3647481242, 5 ALGO, 6 minutes older]
        its creator can take 5 ALGO back, with an update and a call
mainnet, simulated
  PASS  votes_of gives the votes in the box, for every box  [144]
  PASS  refused: the writer: one vote more
  PASS  refused: the writer: no votes
  PASS  refused: the writer: another document
  PASS  refused: the writer: no documents
  PASS  refused: a stranger: the same text
  PASS  refused: the writer: delete a box
  PASS  refused: the writer: update the application
  PASS  refused: a stranger: update the application
  PASS  refused: the writer: delete the application
  PASS  refused: a stranger: delete the application
  PASS  accepted: the writer: another permission (that is its work)
  PASS  accepted: the creator: one vote more
  OPEN  accepted: P4 the creator: delete the application
mainnet, subscriptions
  PASS  the boxes have the subscriptions that Subtopia has, and no others  [1 active of 29]
  PASS  no discount exists there now: it would stop the updates (P3)
  PASS  a stranger can't create a discount
  OPEN  P3 their admin can: a box named b_d  [Z7KW6BNV…]
  OPEN  P13 a key that was taken off its own account signs for that admin  [V425B2DA…, whose account signs with FAG6RGCQ…]
  PASS  and the key that replaced it there can't
        accounts rekeyed to it: 1; the admin last sent a transaction on 2026-12-24
        it has signed 271 transactions: 265 calls, by app {3647489997: 255, 3807180709: 6, 2685515413: 2, 3647481242: 1, 2685642355: 1}
        and 6 transfers, to 6TKVYJRL, L7PC3XMW, PCXATSSL, V425B2DA, XHDRSZRP
        it can spend the admin's own 20.6 ALGO
        it can take out what subscribers pay: 0 ASASTATS now
        it can set a tier's price to 0, or close the tier to new subscribers
        it can replace the older app 2685515413, which has 30 ALGO
        LENOXYRS…, Subtopia, can replace the programs of the tiers and of the payments
testnet: Permission dApp 750094865
  PASS  the deployed program is the audited one, with a writer in it  [a0d52e9b3b51f3ba, writer ILGHGDF2…]
  PASS  its clear program only approves
  PASS  the creator and the writer sign with different keys  [creator D7CEQXTD… signs with D7CEQXTD…]
  OPEN  one key is this app's creator and the Voting dApp's admin (V1 of that audit)
  PASS  every update was found: as many as the application counts  [2 updates in 643 calls]
  PASS  only the creator and the writer ever changed anything  [241 delete by the creator, 2 update of the application by the creator, 380 write by the creator]
  PASS  replaying every write gives today's boxes, byte for byte  [139]
  PASS  in every box votes are the whole part of its documents' sum  [139 seats, 119,526,323 votes]
  PASS  and permission is documents + subscription + staking
  PASS  nobody has staking values
  PASS  no seat has more than the 15 documents the scripts read (P8)  [9]
PASS 40, OPEN 6, FIXED 1
```

## `./verify-votes.py`

```
The boxes and the project's files
  PASS  the seats with votes are the seats in the files  [139]
  PASS  every seat has its documents' amounts, at most 0.000001 less  [135 equal, 4 less]
  PASS  and no seat loses a whole vote by that (P12)
        119,526,361.263170 votes
        13 amounts, 10,521,153 votes, are at another address than the files': 9 merged accounts, the project's word
  OPEN  P1 today's code would write other documents than the chain has  [22 of 139 seats would be the same]
The files and the DAO's public updates
  SKIP  update 6: the page gives no amount for each seat  [7 seats, 1,986,979 votes]
  PASS  update 9: every seat in the file was published  [20 seats]
  PASS  update 12: every seat in the file was published  [8 seats]
  PASS  update 13: every seat in the file was published  [9 seats]
  PASS  update 14: every seat in the file was published  [8 seats]
  PASS  update 14: a seat that isn't on chain is one the project's wiki has as waiting  [618,034]
  PASS  update 16: every seat in the file was published  [14 seats]
  PASS  update 17: every seat in the file was published  [13 seats]
  PASS  update 18: every seat in the file was published  [10 seats]
  PASS  update 18: a seat that isn't on chain is one the project's wiki has as waiting  [500,000]
  PASS  update 19: every seat in the file was published  [83 seats]
  PASS  update 19: and has the published address, where one was given  [54 amounts, 8,233,523 votes]
  SKIP  open letter: the page gives no amount for each seat  [34 seats, 37,594,000 votes]
        seats the wiki has as waiting: 5, 3 of them the open letter's
        79,945,382 of 119,526,361 votes were compared with a published amount
PASS 14, SKIP 2, OPEN 1
```

## `./run-attacks.sh -s`

Without the lines about each transaction. Under each budget test: what a call used, of 700.

```
attacks.py::TestWorks::test_works_the_updater_as_intended PASSED
attacks.py::TestWorks::test_works_update_app_with_a_new_writer PASSED
attacks.py::TestRefused::test_refused_a_stranger_everything PASSED
attacks.py::TestRefused::test_refused_the_writer_deleting_or_updating PASSED
attacks.py::TestRefused::test_refused_any_other_on_completion PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[0] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[34] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[36] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[8960] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[72057594037927971] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[18446744073709551615] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_documents[none] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_documents[one] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_documents[swapped] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_documents[amount] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_documents[number] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_documents[extra] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_documents[twice] PASSED
attacks.py::TestRefused::test_refused_line_breaks_anywhere PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[empty] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[short] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[pads] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[two-pads] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[one-pad] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[space] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[url-minus] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[url-line] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[nul] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[utf8] PASSED
attacks.py::TestRefused::test_refused_malformed_text_from_the_writer[breaks] PASSED
attacks.py::TestRefused::test_refused_votes_in_a_new_box PASSED
attacks.py::TestRefused::test_refused_names_that_are_not_an_address PASSED
attacks.py::TestRefused::test_refused_arguments_whose_length_lies PASSED
attacks.py::TestRefused::test_refused_through_another_application PASSED
attacks.py::TestRefused::test_refused_in_a_group_with_the_creator PASSED
attacks.py::TestRefused::test_refused_an_old_reading_undoing_the_creators_change PASSED
attacks.py::TestRefused::test_refused_anybody_but_the_creator_without_a_writer PASSED
attacks.py::TestRefused::test_refused_no_call_takes_ALGO_from_the_application PASSED
attacks.py::TestRefused::test_refused_no_call_passes_the_budget[today] PASSED
    172 characters: write_box, writer: 124; write_box, creator: 73; votes_of: 31; delete_box: 39
attacks.py::TestRefused::test_refused_no_call_passes_the_budget[readable] PASSED
    244 characters: write_box, writer: 124; write_box, creator: 73; votes_of: 31; delete_box: 39
attacks.py::TestRefused::test_refused_no_call_passes_the_budget[largest] PASSED
    2008 characters: write_box, writer: 124; write_box, creator: 73; votes_of: 31; delete_box: 39
attacks.py::TestWeakness::test_weakness_P2_what_a_stolen_writer_wrote_stays PASSED
attacks.py::TestWeakness::test_weakness_P2_a_new_permission_for_a_tier_never_arrives PASSED
attacks.py::TestWeakness::test_weakness_P3_a_discount_on_subtopia_stops_every_update PASSED
attacks.py::TestWeakness::test_weakness_P3_no_ALGO_for_one_box_stops_every_update PASSED
attacks.py::TestWeakness::test_weakness_P3_one_odd_box_ends_every_cycle PASSED
attacks.py::TestWeakness::test_weakness_P4_deleting_the_app_ends_every_seats_vote PASSED
attacks.py::TestWeakness::test_weakness_P5_the_creators_text_is_not_checked[] PASSED
attacks.py::TestWeakness::test_weakness_P5_the_creators_text_is_not_checked[test_value] PASSED
attacks.py::TestWeakness::test_weakness_P5_the_creators_text_is_not_checked[35 votes, by hand] PASSED
attacks.py::TestWeakness::test_weakness_P5_votes_that_are_not_the_documents_sum PASSED
attacks.py::TestWeakness::test_weakness_P6_the_node_chooses_the_program_and_the_fee PASSED
attacks.py::TestWeakness::test_weakness_P6_the_service_pays_the_fee_its_node_names PASSED
attacks.py::TestWeakness::test_weakness_P8_the_sixteenth_document_is_dropped PASSED
properties.py::test_the_writer_can_do_what_the_rule_says_and_no_more PASSED
properties.py::test_up_to_15_documents_survive_the_scripts PASSED
56 passed in 44.90s
```

## `./mutate.py`

The two that both miss make no difference to a real box: 64 characters never decode to more
than 48 bytes, and `votes_of` returns only the first 8 of the bytes it decodes.

```
  unit tests attacks    change
  caught     caught     drop: 'Only creator can update application'  (line 45)
  caught     caught     drop: 'Only creator can delete application'  (line 54)
  caught     caught     drop: 'Only creator or writer can write to boxes'  (line 68)
  caught     caught     drop: 'Box name must be exactly 32 bytes'  (line 85)
  caught     caught     drop: 'Only creator can delete boxes'  (line 107)
  caught     caught     drop: 'Box name must be exactly 32 bytes'  (line 116)
  caught     caught     drop: 'Value is too short'  (line 149)
  MISSED     caught     drop: 'Value is not valid'  (line 154)
  caught     caught     drop: "Writer can't change votes"  (line 165)
  caught     caught     drop: "Writer can't change documents"  (line 166)
  caught     caught     swap: if not is_creator: -> if is_creator:
  caught     caught     swap: value.length >= STARTING_CHARACTERS -> value.length > STARTING_CHARACTERS
  MISSED     MISSED     swap: starting.length == 48 -> starting.length >= 48
  MISSED     caught     swap: starting.length == 48 -> starting.length >= 47
  caught     caught     swap: votes = op.bzero(8) -> votes = op.extract(starting, 0, 8)
  caught     caught     swap: documents = Bytes() -> documents = op.substring(value, STARTING_CHARACTERS, value.length)
  caught     caught     swap: assert op.extract(starting, 0, 8) == votes -> assert op.extract(starting, 0, 7) == op.extract(votes, 0, 7)
  MISSED     caught     swap: assert op.extract(starting, 0, 8) == votes -> assert op.extract(starting, 1, 7) == op.extract(votes, 1, 7)
  caught     caught     swap: == documents -> != documents
  caught     caught     swap: op.substring(value, STARTING_CHARACTERS, value.length) == documents -> value.length == STARTING_CHARACTERS + documents.length
  caught     caught     swap: documents = op.substring(current, STARTING_CHARACTERS, current.length) -> documents = op.substring(current, 0, 0)
  caught     caught     swap: op.Box.delete(actual_box_name) -> pass
  caught     caught     swap: return arc4.UInt64(0) -> return arc4.UInt64(1)
  caught     caught     swap: op.extract_uint64(raw, 0) -> op.extract_uint64(raw, 1)
  MISSED     MISSED     swap: op.extract(value, 0, 12) -> op.extract(value, 0, 16)
  caught     caught     swap: op.Box.put(actual_box_name, actual_value) -> op.Box.put(actual_box_name, value_bytes)
unit_tests: 21 of 26 caught
attacks: 24 of 26 caught
```

## `./run-web.sh`

```
test_web.py::test_works_the_updater_goes_on_after_a_refused_call PASSED
test_web.py::test_weakness_P3_a_discount_hangs_the_updater_for_good PASSED
test_web.py::test_works_signing_in_brings_votes_and_permission PASSED
test_web.py::test_weakness_P9_signing_in_loads_the_writers_words PASSED
test_web.py::test_weakness_P11_a_seat_that_is_gone_keeps_votes_and_permission PASSED
test_web.py::test_weakness_P11_after_another_address_a_subscription_never_arrives PASSED
test_web.py::test_weakness_P10_a_large_permission_stops_signing_in[9223372036854775807] PASSED
test_web.py::test_weakness_P10_a_large_permission_stops_signing_in[9223372036854775808] PASSED
test_web.py::test_weakness_P10_a_large_permission_stops_signing_in[18446744073709551615] PASSED
9 passed in 24.89s
```

## The project's own tests

On a copy without its `.env`, with this audit's private node in place of AlgoKit's, and
without `test_integration_testnet.py`, which signs and sends on testnet: 256 passed, 218 of
them unit tests.
