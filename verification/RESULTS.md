# Recorded output

Run 2026-12-24 against permission-dapp `1425dba`, frontend `87a6f16`, mainnet app
`3647489997` and testnet app `750094865`, with PuyaPy 5.9.0 and a private node of algod
5.0.2.

## `./verify.py`

```
Access control
  PASS  five entry points  [create_application, update_application, write_box, delete_box, votes_of]
  PASS  two of them refuse anyone but the creator, before doing anything else  [delete_box, update_application]
  PASS  write_box refuses anyone but the creator and the writer, before anything else
  PASS  the writer's value is checked before the box is touched
  PASS  and everybody's, the creator's too, before that (P5)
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
  PASS  and the hash the report names, with zeros for the writer  [409 bytes, sha256 9e4928c718b9bbb6a9250cb45f45a81226f8e322d2de0b646c3734379fabb256]
  PASS  the ARC-56 file has the same program, without a writer
  PASS  the clear program is the committed one
Copies that have to agree
  PASS  the contract's 64 characters are the scripts' 48 bytes, or six numbers
  PASS  12 characters more for each document
  PASS  the Voting dApp's tally reads the same votes
  FIXED P12 the Voting dApp is tested with an older copy of this program
Findings
  FIXED P1 the code gives the latest document another number than the chain (11)  [11]
  FIXED P1 no script can add a document to the seats there are
  FIXED P2 the updater leaves a permission that nothing backs
  FIXED P2 and one that isn't what the subscription gives
  FIXED P3 a discount created on Subtopia stops every update
  FIXED P3 one failed write ends the cycle for everybody else  [ExceptionGroup]
  FIXED P4 the application can be deleted
  FIXED P6 update_app signs whatever program the node returns  [The node compiled another program!]
  FIXED P6 and any fee it names  [1000]
  FIXED P7 the README says Testnet, the script it names creates a Mainnet application
  FIXED P8 the scripts drop the 16th document of a seat  [16 of 16 read]
  FIXED P9 the website asks for a node's address and gets the writer's words too
  FIXED P12 CI doesn't compile the contract
  FIXED P12 the docs link the older application
  FIXED P12 the next document's amounts lose their last digit on the way to the chain
PASS 19, FAIL 0, SKIP 0, OPEN 0, FIXED 16
```

## `./verify-chain.py`

Three lines read `OPEN`. The creator's one key ([P5](../findings/P5-creator-unchecked.md)) and the old
key ([P13](../findings/P13-retired-key.md)) are accepted by the project. The line about one key for two
roles is the Voting dApp's
[V1](https://github.com/asastats/asastats-voting-dapp-audit/blob/main/findings/V1-one-key.md); on
testnet one test account has both roles.

```
mainnet: Permission dApp 3647489997
  PASS  the deployed program is the audited one, with a writer in it  [9e4928c718b9bbb6, writer ZVR6FD4E…]
  PASS  its clear program only approves
  PASS  the creator and the writer sign with different keys  [creator V425B2DA… signs with FAG6RGCQ…]
  FIXED one key is this app's creator and the Voting dApp's admin (V1 of that audit)
  PASS  every update was found: as many as the application counts  [4 updates in 272 calls]
  PASS  only the creator and the writer ever changed anything  [4 delete by the creator, 4 update of the application by the creator, 252 write by the creator]
  PASS  replaying every write gives today's boxes, byte for byte  [140]
  PASS  in every box votes are the whole part of its documents' sum  [139 seats, 119,526,323 votes]
  PASS  and permission is documents + subscription + staking
  PASS  nobody has staking values
  PASS  no seat has more than the 40 documents that fit in a call  [9]
  PASS  no seat's votes or documents changed since they were first written
  PASS  largest seat fits the Voting dApp (V5 of that audit)
  PASS  its account isn't rekeyed
        its account has 15.000014 ALGO, 8.185214 not locked: 200 new boxes (P3)
  OPEN  P5 one key is enough to sign for the creator  [261 of its 261 calls]
  FIXED P12 boxes that hold only zeros lock ALGO  [0]
  FIXED P7 an application nobody uses holds ALGO  [3647481242]
        it paid back 5 ALGO and was deleted
mainnet, simulated
  PASS  votes_of gives the votes in the box, for every box  [140]
  PASS  refused: the writer: one vote more
  PASS  refused: the writer: no votes
  PASS  refused: the writer: another document
  PASS  refused: the writer: no documents
  PASS  refused: the creator: one vote more without a document (P5)
  PASS  refused: a stranger: the same text
  PASS  refused: the writer: delete a box
  PASS  refused: the writer: update the application
  PASS  refused: a stranger: update the application
  PASS  refused: the writer: delete the application
  PASS  refused: a stranger: delete the application
  PASS  refused: the creator: delete the application
  PASS  accepted: the writer: another permission (that is its work)
  PASS  accepted: the creator: one vote more, with its document
mainnet, subscriptions
  PASS  the boxes have the subscriptions that Subtopia has, and no others  [1 active of 29]
  PASS  no discount exists there now
  PASS  a stranger can't create a discount
  PASS  their admin can: a box named b_d (P3)  [Z7KW6BNV…]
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
  PASS  the deployed program is the audited one, with a writer in it  [9e4928c718b9bbb6, writer ILGHGDF2…]
  PASS  its clear program only approves
  PASS  the creator and the writer sign with different keys  [creator D7CEQXTD… signs with D7CEQXTD…]
  OPEN  one key is this app's creator and the Voting dApp's admin (V1 of that audit)
  PASS  every update was found: as many as the application counts  [3 updates in 668 calls]
  PASS  only the creator and the writer ever changed anything  [253 delete by the creator, 3 update of the application by the creator, 392 write by the creator]
  PASS  replaying every write gives today's boxes, byte for byte  [139]
  PASS  in every box votes are the whole part of its documents' sum  [139 seats, 119,526,323 votes]
  PASS  and permission is documents + subscription + staking
  PASS  nobody has staking values
  PASS  no seat has more than the 40 documents that fit in a call  [9]
PASS 43, OPEN 3, FIXED 3
```

## `./verify-votes.py`

```
The boxes and the project's files
  PASS  the seats with votes are the seats in the files  [139]
  PASS  every seat has its documents' amounts, at most 0.000001 less  [135 equal, 4 less]
  PASS  and no seat loses a whole vote by that (P12)
        119,526,361.263170 votes
        13 amounts, 10,521,153 votes, are at another address than the files': 9 merged accounts, the project's word
  FIXED P1 today's code would write other documents than the chain has  [139 of 139 seats would be the same]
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
PASS 14, SKIP 2, FIXED 1
```

## `./run-attacks.sh -s`

Without the lines about each transaction. Under each budget test: what a call used, of 700.

```
attacks.py::TestWorks::test_works_the_updater_as_intended PASSED
attacks.py::TestWorks::test_works_update_app_with_a_new_writer PASSED
attacks.py::TestRefused::test_refused_a_stranger_everything PASSED
attacks.py::TestRefused::test_refused_the_writer_deleting_or_updating PASSED
attacks.py::TestRefused::test_refused_P4_deleting_the_application PASSED
attacks.py::TestRefused::test_refused_P5_a_text_nobody_can_read[empty] PASSED
attacks.py::TestRefused::test_refused_P5_a_text_nobody_can_read[word] PASSED
attacks.py::TestRefused::test_refused_P5_a_text_nobody_can_read[sentence] PASSED
attacks.py::TestRefused::test_refused_P5_a_text_nobody_can_read[cut] PASSED
attacks.py::TestRefused::test_refused_P5_a_text_nobody_can_read[longer] PASSED
attacks.py::TestRefused::test_refused_P5_a_text_nobody_can_read[breaks] PASSED
attacks.py::TestRefused::test_refused_P5_votes_that_are_not_the_documents_sum[0] PASSED
attacks.py::TestRefused::test_refused_P5_votes_that_are_not_the_documents_sum[34] PASSED
attacks.py::TestRefused::test_refused_P5_votes_that_are_not_the_documents_sum[36] PASSED
attacks.py::TestRefused::test_refused_P5_votes_that_are_not_the_documents_sum[1000000000] PASSED
attacks.py::TestRefused::test_refused_P5_votes_that_are_not_the_documents_sum[72057594037927971] PASSED
attacks.py::TestRefused::test_refused_P5_votes_that_are_not_the_documents_sum[18446744073709551615] PASSED
attacks.py::TestRefused::test_refused_P5_a_sum_that_does_not_fit PASSED
attacks.py::TestRefused::test_refused_any_other_on_completion PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[0] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[34] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[36] PASSED
attacks.py::TestRefused::test_refused_the_writer_changing_votes[1000000] PASSED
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
    172 characters: write_box, writer: 276; write_box, creator: 239; votes_of: 31; delete_box: 39
attacks.py::TestRefused::test_refused_no_call_passes_the_budget[largest] PASSED
    544 characters: write_box, writer: 671; write_box, creator: 634; votes_of: 31; delete_box: 39
attacks.py::TestScripts::test_refused_P1_votes_without_the_new_document PASSED
attacks.py::TestScripts::test_refused_P2_what_a_stolen_writer_wrote PASSED
attacks.py::TestScripts::test_refused_P2_an_old_permission_of_a_tier PASSED
attacks.py::TestScripts::test_refused_P3_a_discount_on_subtopia_stopping_the_updates PASSED
attacks.py::TestScripts::test_refused_P3_no_ALGO_for_one_box_stopping_the_others PASSED
attacks.py::TestScripts::test_refused_P3_one_odd_box_stopping_the_others PASSED
attacks.py::TestScripts::test_refused_P6_another_program_from_the_node PASSED
attacks.py::TestScripts::test_refused_P6_the_fee_the_node_names PASSED
attacks.py::TestScripts::test_refused_P8_the_sixteenth_document_being_dropped PASSED
properties.py::test_the_writer_can_do_what_the_rule_says_and_no_more PASSED
properties.py::test_the_creator_can_write_every_well_formed_text_and_no_other PASSED
properties.py::test_up_to_15_documents_survive_the_scripts PASSED
64 passed in 54.65s
```

## `./mutate.py`

The attacks miss two. With a text too short by a document, the next line's subtraction fails on
the AVM, so it's refused all the same. A difference in the highest byte of the votes needs a box
whose votes its documents don't give, and this program lets nobody write one; a unit test puts
one into the library's ledger.

```
  unit tests attacks    change
  caught     caught     drop: 'Only creator can update application'  (line 50)
  caught     caught     drop: 'Only creator or writer can write to boxes'  (line 65)
  caught     caught     drop: 'Box name must be exactly 32 bytes'  (line 82)
  caught     caught     drop: 'Only creator can delete boxes'  (line 105)
  caught     caught     drop: 'Box name must be exactly 32 bytes'  (line 114)
  caught     caught     drop: 'Value is not valid'  (line 153)
  caught     caught     drop: 'Value is too short'  (line 154)
  caught     caught     drop: 'Value has a part of a document'  (line 155)
  caught     caught     drop: "Votes are not the documents' sum"  (line 165)
  caught     caught     drop: "Writer can't change votes"  (line 186)
  caught     caught     drop: "Writer can't change documents"  (line 187)
  caught     caught     swap: if not is_creator: -> if is_creator:
  caught     caught     swap: self._check_value(actual_value)
        if not is_creator: -> if not is_creator:
            self._check_value(actual_value)
  caught     caught     swap: raw.length >= STARTING_BYTES -> raw.length > STARTING_BYTES
  caught     MISSED     swap: raw.length >= STARTING_BYTES -> raw.length + DOCUMENT_BYTES >= STARTING_BYTES
  caught     caught     swap: raw.length * 4 == value.length * 3 -> raw.length * 4 <= value.length * 3
  caught     caught     swap: ) % DOCUMENT_BYTES == 0 -> ) % 3 == 0
  caught     caught     swap: position = UInt64(STARTING_BYTES) -> position = UInt64(STARTING_BYTES + DOCUMENT_BYTES)
  caught     caught     swap: position += DOCUMENT_BYTES -> position += DOCUMENT_BYTES * 2
  caught     caught     swap: total += op -> total = op
  caught     caught     swap: total // MICRO -> (total + MICRO // 2) // MICRO
  caught     caught     swap: op.extract_uint64(raw, 0) == total -> op.extract_uint64(raw, 0) <= total
  caught     caught     swap: op.extract_uint64(raw, 0) == total -> op.extract_uint64(raw, 0) >= total
  caught     caught     swap: op.extract_uint64(raw, 0) == total // MICRO -> op.extract_uint32(raw, 4) == total // MICRO
  caught     caught     swap: votes = UInt64(0) -> votes = self._votes(value)
  caught     caught     swap: documents = Bytes() -> documents = op.substring(value, STARTING_CHARACTERS, value.length)
  caught     caught     swap: self._votes(value) == votes -> self._votes(value) <= votes
  caught     MISSED     swap: self._votes(value) == votes -> self._votes(value) % 2**56 == votes % 2**56
  caught     caught     swap: == documents -> != documents
  caught     caught     swap: op.substring(value, STARTING_CHARACTERS, value.length) == documents -> value.length == STARTING_CHARACTERS + documents.length
  caught     caught     swap: documents = op.substring(current, STARTING_CHARACTERS, current.length) -> documents = op.substring(current, 0, 0)
  caught     caught     swap: op.Box.delete(actual_box_name) -> pass
  caught     caught     swap: return arc4.UInt64(0) -> return arc4.UInt64(1)
  caught     caught     swap: return op.extract_uint64(raw, 0) -> return op.extract_uint64(raw, 1)
unit_tests: 34 of 34 caught
attacks: 32 of 34 caught
```

## `./run-web.sh`

```
test_web.py::test_works_the_updater_goes_on_after_a_refused_call PASSED
test_web.py::test_refused_P3_an_error_that_cannot_be_sent_hanging_the_updater PASSED
test_web.py::test_refused_P3_a_discount_causing_an_error PASSED
test_web.py::test_works_signing_in_brings_votes_and_permission PASSED
test_web.py::test_refused_P9_signing_in_loading_the_writers_words PASSED
test_web.py::test_works_a_seat_that_is_gone_keeps_votes_and_permission PASSED
test_web.py::test_refused_P11_votes_of_the_address_before_blocking_a_subscription PASSED
test_web.py::test_refused_P10_a_large_permission_stopping_a_sign_in[9223372036854775807] PASSED
test_web.py::test_refused_P10_a_large_permission_stopping_a_sign_in[9223372036854775808] PASSED
test_web.py::test_refused_P10_a_large_permission_stopping_a_sign_in[18446744073709551615] PASSED
10 passed in 15.42s
```

## The project's own tests

On a copy without its `.env`, with this audit's private node in place of AlgoKit's, and
without `test_integration_testnet.py`, which signs and sends on testnet: 341 passed, 307 of
them unit tests. The project's CI runs that file too: it passed against the new program on testnet.
