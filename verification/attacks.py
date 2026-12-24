"""Attacks on the compiled Permission dApp, on a throwaway node (see run-attacks.sh).

A test named `refused` passes when the contract, or the scripts, refuse. With a finding in
its name it was the attack that showed the weakness, turned round after the fix.
`works` are controls: the same tools, used as intended.
"""

import base64
import json
import time
from unittest import mock

import foundation
import helpers
import pytest
from algokit_utils import AlgorandClient
from algosdk import transaction
from algosdk.encoding import decode_address
from algosdk.error import AlgodHTTPError
from algosdk.logic import get_application_address
from algosdk.transaction import OnComplete
from algosdk.v2client.algod import AlgodClient
from configuration import SUBSCRIPTION_PERMISSIONS
from helpers import deserialize_values_data, serialize_values
from private import (
    ARTIFACTS,
    BOX_COST,
    DAY,
    DELETE,
    TIERS,
    U64,
    VOTES_OF,
    WRITE,
    Dapp,
    Node,
    arg,
    b64,
)

ONLY_WRITERS = "Only creator or writer can write to boxes"
ONLY_NOOP = "txn OnCompletion; !; assert"
VOTES, DOCUMENTS = "Writer can't change votes", "Writer can't change documents"
SUM = "Votes are not the documents' sum"
NOT_VALID = (
    "Value is not valid",
    "base64_decode",
    "Value is too short",
    "Value has a part of a document",
)
# votes, permission, subscription pair, staking pair, then two documents
HELD = [35, 35_000_009, 5, 4, 0, 5, 30_000_000, 6, 5_000_000, 11]
TEXT = serialize_values(HELD)
_, CLUSTER, _ = SUBSCRIPTION_PERMISSIONS[TIERS["Cluster"]]


@pytest.fixture(scope="session")
def algorand():
    return AlgorandClient.from_environment()


@pytest.fixture()
def d(algorand):
    return Dapp(algorand)


@pytest.fixture()
def seat(d):
    """The address of a governor whose box the creator wrote."""
    address = d.account().address
    d.write(d.creator, address, TEXT)
    return address


def subscription(days=20):
    """Subtopia's box of one subscriber: asset, type, start, end, duration."""
    now = int(time.time())
    fields = (777, 2, now - 10 * DAY, now + days * DAY, 30 * DAY)
    return b"".join(value.to_bytes(8, "big") for value in fields)


class TestWorks:
    def test_works_the_updater_as_intended(self, d, seat):
        """New subscribers get a box, expired ones lose the value, votes stay."""
        new, expired = (d.account().address for _ in range(2))
        amount, permission, _ = SUBSCRIPTION_PERMISSIONS[TIERS["Intro"]]
        subscriber = [0, permission, amount, permission, 0, 0]
        d.write(d.writer, expired, serialize_values(subscriber))
        d.write(d.creator, seat, serialize_values([35, 35_000_004, 5, 4, 0, 0, *HELD[6:]]))
        d.run_updater({TIERS["Intro"]: {decode_address(new): subscription()}})
        assert deserialize_values_data(d.box(new)) == subscriber
        assert deserialize_values_data(d.box(expired)) == [0] * 6
        assert deserialize_values_data(d.box(seat)) == [35, 35_000_000, 0, 0, 0, 0, *HELD[6:]]
        assert d.votes(seat) == 35

    def test_works_update_app_with_a_new_writer(self, d, seat):
        """The answer to a stolen writer's key: compile another writer in."""
        thief, d.writer = d.writer, d.account()
        with pytest.raises(AlgodHTTPError):
            d.write(d.writer, seat, TEXT)
        d.run_update_app()
        d.teal = d.teal.replace(
            decode_address(thief.address).hex().encode(),
            decode_address(d.writer.address).hex().encode(),
        )
        with d.refuses(ONLY_WRITERS):
            d.write(thief, seat, TEXT)
        d.write(d.writer, seat, TEXT)
        assert d.box(seat) == TEXT


class TestRefused:
    def test_refused_a_stranger_everything(self, d, seat):
        other = d.account().address
        for address in (seat, other):
            for text in (TEXT, serialize_values([0] * 6), ""):
                with d.refuses(ONLY_WRITERS):
                    d.write(d.stranger, address, text)
        with d.refuses("Only creator can delete boxes"):
            d.delete_box(d.stranger, seat)
        with d.refuses("Only creator can update application"):
            d.update(d.stranger, d.program)
        assert d.box(seat) == TEXT and d.box(other) is None
        assert d.deployed() == d.program

    def test_refused_the_writer_deleting_or_updating(self, d, seat):
        with d.refuses("Only creator can delete boxes"):
            d.delete_box(d.writer, seat)
        with d.refuses("Only creator can update application"):
            d.update(d.writer, d.program)
        assert d.box(seat) == TEXT

    def test_refused_P4_deleting_the_application(self, d, seat):
        """Nobody can, so the seats keep their votes and the boxes their ALGO."""
        for account in (d.creator, d.writer, d.stranger):
            with d.refuses("err [txn OnCompletion"):
                d.call(account, complete=OnComplete.DeleteApplicationOC)
        assert d.votes(seat) == 35

    @pytest.mark.parametrize(
        "text",
        ["", "test_value", "35 votes, by hand", TEXT[:-4], TEXT + "AAAA", TEXT + "\r\n\r\n"],
        ids="empty word sentence cut longer breaks".split(),
    )
    def test_refused_P5_a_text_nobody_can_read(self, d, seat, text):
        """From the creator too."""
        for account in (d.creator, d.writer):
            with d.refuses(*NOT_VALID):
                d.write(account, seat, text)
        assert d.votes(seat) == 35

    @pytest.mark.parametrize("votes", [0, 34, 36, 10**9, 35 + (1 << 56), U64])
    def test_refused_P5_votes_that_are_not_the_documents_sum(self, d, seat, votes):
        for account in (d.creator, d.writer):
            with d.refuses(SUM):
                d.write(account, seat, serialize_values([votes] + HELD[1:]))
        assert d.votes(seat) == 35

    def test_refused_P5_a_sum_that_does_not_fit(self, d, seat):
        """The smallest that passes 2**64 would count as no votes at all."""
        text = serialize_values([0] * 6 + [U64, 1, 1, 2])
        with d.refuses("+ [extract_uint64"):
            d.write(d.creator, seat, text)
        assert d.votes(seat) == 35

    def test_refused_any_other_on_completion(self, d, seat):
        """Even the creator can't update or delete through a method call."""
        name = decode_address(seat)
        calls = (d.write_args(seat, TEXT), (DELETE, arg(name)), (VOTES_OF, name))
        for args in calls:
            for complete in (
                OnComplete.OptInOC,
                OnComplete.CloseOutOC,
                OnComplete.UpdateApplicationOC,
                OnComplete.DeleteApplicationOC,
            ):
                programs = {}
                if complete is OnComplete.UpdateApplicationOC:
                    programs = {"approval_program": d.program, "clear_program": d.clear}
                with d.refuses(ONLY_NOOP):
                    d.call(d.creator, *args, names=[name], complete=complete, **programs)
        for complete in (OnComplete.NoOpOC, OnComplete.OptInOC, OnComplete.CloseOutOC):
            with pytest.raises(AlgodHTTPError):  # calls without arguments
                d.call(d.creator, complete=complete)
        assert d.box(seat) == TEXT

    @pytest.mark.parametrize("votes", [0, 34, 36, 10**6])
    def test_refused_the_writer_changing_votes(self, d, seat, votes):
        """With a document that explains them."""
        with d.refuses(VOTES):
            d.write(d.writer, seat, serialize_values([votes] + HELD[1:6] + [votes * 10**6, 11]))
        assert d.votes(seat) == 35

    @pytest.mark.parametrize(
        "documents",
        [
            [],
            HELD[6:8],
            HELD[8:] + HELD[6:8],
            [30_000_001] + HELD[7:],
            HELD[6:9] + [12],
            HELD[6:] + [0, 1],
            HELD[6:] + HELD[6:],
        ],
        ids="none one swapped amount number extra twice".split(),
    )
    def test_refused_the_writer_changing_documents(self, d, seat, documents):
        with d.refuses(DOCUMENTS, SUM):
            d.write(d.writer, seat, serialize_values(HELD[:6] + documents))
        assert d.box(seat) == TEXT

    def test_refused_line_breaks_anywhere(self, d, seat):
        """The AVM's decoder skips them and Python's too, but not at the same place."""
        for place in range(len(TEXT) + 1):
            for mark in ("\n", "\r", "\r\n\r\n"):
                text = TEXT[:place] + mark + TEXT[place:]
                for tried in {text, text[: len(TEXT)]} - {TEXT}:  # longer, or as long
                    group = d.simulate(
                        d.txn(
                            d.writer.address,
                            *d.write_args(seat, tried),
                            names=[decode_address(seat)],
                        )
                    )
                    assert "failure-message" in group, (place, mark, tried)
                    reason = d.reason(group["failure-message"])
                    assert any(w in reason for w in (*NOT_VALID, SUM, VOTES, DOCUMENTS)), reason

    @pytest.mark.parametrize(
        "text",
        [
            "",
            TEXT[:63],
            "=" * 64,
            TEXT[:62] + "==" + TEXT[64:],
            TEXT[:63] + "=" + TEXT[64:],
            TEXT[:20] + " " + TEXT[21:],
            TEXT[:20] + "-" + TEXT[21:],
            TEXT[:20] + "_" + TEXT[21:],
            TEXT[:20] + "\0" + TEXT[21:],
            TEXT[:20] + "é" + TEXT[22:],
            "\n" * 64 + TEXT,
        ],
        ids="empty short pads two-pads one-pad space url-minus url-line nul utf8 breaks".split(),
    )
    def test_refused_malformed_text_from_the_writer(self, d, seat, text):
        with d.refuses(*NOT_VALID):
            d.write(d.writer, seat, text)
        assert d.box(seat) == TEXT

    def test_refused_votes_in_a_new_box(self, d, seat):
        """Neither invented nor copied from a governor."""
        other = d.account().address
        for text, reason in (
            (TEXT, VOTES),
            (serialize_values([1] + [0] * 5), SUM),
            (serialize_values([0] * 6 + HELD[6:]), SUM),
            (serialize_values([0] * 6 + [1, 1]), DOCUMENTS),
        ):
            with d.refuses(reason):
                d.write(d.writer, other, text)
        assert d.box(other) is None and d.votes(other) == 0

    def test_refused_names_that_are_not_an_address(self, d, seat):
        for name in (b"", b"b_d", decode_address(seat)[:31], decode_address(seat) + b"\0"):
            for account in (d.creator, d.writer):
                with d.refuses("Box name must be exactly 32 bytes"):
                    d.call(account, WRITE, arg(name), arg(TEXT.encode()), names=[name])
            with d.refuses("Box name must be exactly 32 bytes"):
                d.call(d.creator, DELETE, arg(name), names=[name])

    def test_refused_arguments_whose_length_lies(self, d, seat):
        name, text = decode_address(seat), TEXT.encode()
        zero = serialize_values([0] * 6).encode()
        for args in (
            (arg(name), len(text).to_bytes(2, "big") + zero),
            (arg(name), len(zero).to_bytes(2, "big") + text),
            ((32).to_bytes(2, "big") + name + b"\0", arg(text)),
            ((32).to_bytes(2, "big") + name[:31], arg(text)),
            (arg(name),),
            (name, text),
        ):
            for account in (d.creator, d.writer):
                with pytest.raises(AlgodHTTPError, match="logic eval error"):
                    d.call(account, WRITE, *args, names=[name])
        assert d.box(seat) == TEXT

    def test_refused_through_another_application(self, d, seat):
        """An inner call is sent by the calling app, whoever called that one."""
        proxy = helpers.compile_program(
            d.algod,
            b"#pragma version 11\ntxn ApplicationID\nbz done\nitxn_begin\npushint 6\n"
            b"itxn_field TypeEnum\ntxna Applications 1\nitxn_field ApplicationID\n"
            b"txna ApplicationArgs 0\nitxn_field ApplicationArgs\n"
            b"txna ApplicationArgs 1\nitxn_field ApplicationArgs\n"
            b"txna ApplicationArgs 2\nitxn_field ApplicationArgs\n"
            b"itxn_submit\ndone:\npushint 1",
        )
        app_id = d.create(proxy)
        d.pay(d.creator, get_application_address(app_id), 1_000_000)
        for account in (d.creator, d.writer, d.stranger):
            txn = transaction.ApplicationCallTxn(
                account.address,
                d.algod.suggested_params(),
                app_id,
                OnComplete.NoOpOC,
                app_args=d.write_args(seat, serialize_values(HELD[:1] + [9] + HELD[2:])),
                foreign_apps=[d.app_id],
                boxes=[(d.app_id, decode_address(seat))],
            )
            with pytest.raises(AlgodHTTPError, match=f"app={d.app_id}"):
                d.send(account, txn)
        assert d.box(seat) == TEXT

    def test_refused_in_a_group_with_the_creator(self, d, seat):
        """The sender counts per transaction, not per group."""
        name = decode_address(seat)
        forged = d.write_args(seat, serialize_values([99] + HELD[1:6] + [99_000_000, 11]))
        for account, reason in ((d.stranger, ONLY_WRITERS), (d.writer, VOTES)):
            group = transaction.assign_group_id(
                [
                    d.txn(d.creator.address, VOTES_OF, name, names=[name]),
                    d.txn(account.address, *forged, names=[name]),
                ]
            )
            signed = [
                txn.sign(who.private_key) for txn, who in zip(group, (d.creator, account))
            ]
            with d.refuses(reason):
                d.algod.send_transactions(signed)
        assert d.votes(seat) == 35

    def test_refused_an_old_reading_undoing_the_creators_change(self, d, seat):
        """The updater reads all boxes first; the creator may write in between."""
        changed = serialize_values([40, 40_000_009] + HELD[2:6] + [40_000_000, 12])
        d.write(d.creator, seat, changed)
        with d.refuses(VOTES):
            d.write(d.writer, seat, TEXT)
        assert d.box(seat) == changed

    def test_refused_anybody_but_the_creator_without_a_writer(self, d, seat):
        """The ARC-56 file's program, which has no writer, leaves only the creator."""
        spec = helpers.read_json(ARTIFACTS / "PermissionDApp.arc56.json")
        d.update(d.creator, base64.b64decode(spec["byteCode"]["approval"]))
        for account in (d.writer, d.stranger):
            with pytest.raises(AlgodHTTPError, match="assert failed"):
                d.write(account, seat, TEXT)
        d.write(d.creator, seat, TEXT)

    def test_refused_no_call_takes_ALGO_from_the_application(self, d, seat):
        before = d.balance()[0]
        d.write(d.writer, seat, serialize_values([35, 1, 2, 3, 4, 5] + HELD[6:]))
        d.write(d.creator, seat, TEXT)
        d.votes(seat)
        # a fee of 0 is not paid by the application either
        free = d.txn(d.writer.address, *d.write_args(seat, TEXT), names=[decode_address(seat)])
        free.fee = 0
        with pytest.raises(AlgodHTTPError, match="fee"):
            d.send(d.writer, free)
        d.delete_box(d.creator, seat)
        d.update(d.creator, d.program)
        assert d.balance()[0] == before

    @pytest.mark.parametrize("documents", [9, 40], ids="today largest".split())
    def test_refused_no_call_passes_the_budget(self, d, documents):
        """40 documents are the most that fit in a call; with 41 the next write fails."""
        address = d.account().address
        pairs = [value for index in range(documents) for value in (10**12, index)]
        held = serialize_values([documents * 10**6] + [0] * 5 + pairs)
        d.write(d.creator, address, held, references=8)
        name = decode_address(address)
        used = {}
        for method, account, args in (
            ("write_box, writer", d.writer, d.write_args(address, held)),
            ("write_box, creator", d.creator, d.write_args(address, held)),
            ("votes_of", d.stranger, (VOTES_OF, name)),
            ("delete_box", d.creator, (DELETE, arg(name))),
        ):
            group = d.simulate(d.txn(account.address, *args, names=[name] * 8))
            assert "failure-message" not in group, group["failure-message"]
            used[method] = group["app-budget-consumed"]
        print(f"{len(held)} characters:", used)
        assert max(used.values()) <= 700


class TestScripts:
    """The service that writes the boxes, and update_app, against the same attacks as before."""

    def raises(self, d, *messages, subscriptions=None):
        """The cycle ends with one error, which names all of `messages`."""
        with pytest.raises(ExceptionGroup) as caught:
            d.run_updater(subscriptions)

        def leaves(error):
            inner = getattr(error, "exceptions", None)
            return [str(error)] if inner is None else sum(map(leaves, inner), [])

        found = leaves(caught.value)
        for message in messages:
            assert any(message in text for text in found), found

    def test_refused_P1_votes_without_the_new_document(self, d, seat, tmp_path):
        """add_document writes it for the seats there are, and only that."""
        new = d.account().address
        path = tmp_path / "allocations.json"
        path.write_text(json.dumps({seat: 2.5, new: 7}))
        with (
            mock.patch.dict(foundation.DAO_DISCUSSIONS_DOCS, {"update-20": 12}),
            mock.patch.object(foundation, "_document_path", lambda *args, **kwargs: path),
            d.scripts(foundation, Node),
        ):
            assert len(foundation.add_document("update-20", network="mainnet")) == 2
            assert d.box(seat) == TEXT and d.box(new) is None, "it only says what it would do"
            foundation.add_document("update-20", network="mainnet", write=True)
            assert foundation.add_document("update-20", network="mainnet", write=True) == {}
        assert d.votes(seat) == 37 and d.votes(new) == 7
        assert deserialize_values_data(d.box(seat))[6:] == HELD[6:] + [2_500_000, 12]

    def test_refused_P2_what_a_stolen_writer_wrote(self, d, seat):
        """The next cycle takes it back and says so, also before the key is replaced."""
        friend = d.account().address
        given = serialize_values([0, CLUSTER, 0, 0, 0, 0])
        for replaced in (False, True):
            d.write(d.writer, friend, given)
            d.write(d.writer, seat, serialize_values([35, CLUSTER, 0, 0, 0, 0] + HELD[6:]))
            if replaced:
                d.writer = d.account()
                d.run_update_app()
            self.raises(d, *(f"Permissions of {who} aren't backed" for who in (friend, seat)))
            assert deserialize_values_data(d.box(friend)) == [0] * 6
            assert deserialize_values_data(d.box(seat)) == [35, 35 * 10**6] + [0] * 4 + HELD[6:]
            d.run_updater()

    def test_refused_P2_an_old_permission_of_a_tier(self, d, monkeypatch):
        """The same price with another permission: subscribers get the new one."""
        address = d.account().address
        subscribed = {TIERS["Intro"]: {decode_address(address): subscription()}}
        d.run_updater(subscribed)
        amount, permission, name = SUBSCRIPTION_PERMISSIONS[TIERS["Intro"]]
        monkeypatch.setitem(
            SUBSCRIPTION_PERMISSIONS, TIERS["Intro"], (amount, permission * 2, name)
        )
        self.raises(d, f"Permissions of {address}", subscriptions=subscribed)
        assert deserialize_values_data(d.box(address))[1] == permission * 2
        d.run_updater(subscribed)

    @pytest.fixture()
    def expired(self, d):
        """Somebody whose Cluster subscription is over but still in the box."""
        return self.expire(d)

    def expire(self, d):
        address = d.account().address
        amount, permission, _ = SUBSCRIPTION_PERMISSIONS[TIERS["Cluster"]]
        d.write(d.writer, address, serialize_values([0, permission, amount, permission, 0, 0]))
        return address

    def cleared(self, d, expired):
        return deserialize_values_data(d.box(expired)) == [0] * 6

    def test_refused_P3_a_discount_on_subtopia_stopping_the_updates(self, d, expired):
        """Subtopia keeps a product's discount in one more box, named `b_d`."""
        new = d.account().address
        tier = {decode_address(new): subscription(), b"b_d": bytes(45)}
        d.run_updater({TIERS["Intro"]: tier})
        assert self.cleared(d, expired) and d.box(new)

    def test_refused_P3_no_ALGO_for_one_box_stopping_the_others(self, algorand):
        d = Dapp(algorand, funding=100_000 + 2 * BOX_COST - 1)
        expired, new = self.expire(d), d.account().address
        subscribed = {TIERS["Intro"]: {decode_address(new): subscription()}}
        self.raises(d, "below min", subscriptions=subscribed)
        assert self.cleared(d, expired) and d.box(new) is None
        d.pay(d.stranger, d.address, 1)  # anybody can repair it
        d.run_updater(subscribed)
        assert d.box(new)

    def test_refused_P3_one_odd_box_stopping_the_others(self, d, seat, expired):
        """Its sum doesn't fit in 8 bytes. It's repaired like any other wrong box."""
        d.write(d.writer, seat, serialize_values([35, 0, 1, 0, 0, U64] + HELD[6:]))
        d.run_updater()
        assert self.cleared(d, expired)
        assert deserialize_values_data(d.box(seat)) == [35, 35 * 10**6] + [0] * 4 + HELD[6:]

    def test_refused_P6_another_program_from_the_node(self, d, seat):
        """The node compiles to one with which everybody may do everything."""
        anything = helpers.compile_program(d.algod, b"#pragma version 11\npushint 1\n")

        class Lying(AlgodClient):
            def compile(self, source, *args, **kwargs):
                answer = super().compile(source, *args, **kwargs)
                if "write_box" in source:
                    answer["result"] = b64(anything)
                return answer

        before = d.algod.account_info(d.creator.address)["amount"]
        with pytest.raises(ValueError, match="compiled another program"):
            d.run_update_app(Lying)
        assert d.deployed() == d.program
        assert d.algod.account_info(d.creator.address)["amount"] == before

    def test_refused_P6_the_fee_the_node_names(self, d, monkeypatch):
        """Neither update_app nor the service pays it."""

        def expensive(self, *args, **kwargs):
            params = AlgodClient.suggested_params(self, *args, **kwargs)
            params.flat_fee, params.fee = True, 5_000_000
            return params

        monkeypatch.setattr(Node, "suggested_params", expensive, raising=False)
        friend = d.account().address
        before = d.algod.account_info(d.writer.address)["amount"]
        d.run_updater({TIERS["Cluster"]: {decode_address(friend): subscription()}})
        assert before - d.algod.account_info(d.writer.address)["amount"] == 1000
        assert deserialize_values_data(d.box(friend))[1] == CLUSTER
        before = d.algod.account_info(d.creator.address)["amount"]
        d.run_update_app(Node)
        assert before - d.algod.account_info(d.creator.address)["amount"] == 1000

    def test_refused_P8_the_sixteenth_document_being_dropped(self, d):
        address = d.account().address
        pairs = [value for index in range(16) for value in (10**6, index + 1)]
        d.write(d.creator, address, serialize_values([16, 16 * 10**6 + 1, 1, 1, 0, 0] + pairs))
        assert deserialize_values_data(d.box(address))[6:] == pairs
        d.run_updater()  # it clears the expired subscription
        assert d.votes(address) == 16
        assert deserialize_values_data(d.box(address)) == [16, 16 * 10**6] + [0] * 4 + pairs
