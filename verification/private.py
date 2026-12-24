"""The Permission dApp on a throwaway node, for attacks.py and properties.py.

Everything but the node's address and Subtopia's four apps is the project's own code.
"""

import base64
import os
import re
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from unittest import mock

import deploy
import foundation
import helpers
import network
import pytest
from algosdk import transaction
from algosdk.abi import Method
from algosdk.encoding import decode_address
from algosdk.error import AlgodHTTPError
from algosdk.logic import get_application_address
from algosdk.mnemonic import from_private_key
from algosdk.source_map import SourceMap
from algosdk.transaction import OnComplete
from algosdk.v2client.algod import AlgodClient
from algosdk.v2client.models import SimulateRequest, SimulateRequestTransactionGroup
from configuration import SUBSCRIPTION_PERMISSIONS

helpers.load_dotenv = lambda *args, **kwargs: None  # never read a real .env

WRITE = Method.from_signature("write_box(byte[],string)void").get_selector()
DELETE = Method.from_signature("delete_box(byte[])void").get_selector()
VOTES_OF = Method.from_signature("votes_of(address)uint64").get_selector()
ARTIFACTS = Path(helpers.__file__).parent / "artifacts"
U64 = 2**64 - 1
BOX_COST = 2_500 + 400 * (32 + 64)  # a box without documents, in microALGO
DAY = 86_400
TIERS = {name: app_id for app_id, (_, _, name) in SUBSCRIPTION_PERMISSIONS.items()}


def arg(raw):
    """An ABI byte[] or string: two bytes of length, then the bytes."""
    return len(raw).to_bytes(2, "big") + raw


def b64(raw):
    return base64.b64encode(raw).decode()


@cache
def dispenser(algorand):
    """The private node's funded account; its wallet is slow to open."""
    return algorand.account.localnet_dispenser()


class Node(AlgodClient):
    """The private node; Subtopia's four apps are played from `subscriptions`."""

    subscriptions = {}  # tier's app ID: {box name: box value}

    def application_boxes(self, app_id, *args, **kwargs):
        if app_id in SUBSCRIPTION_PERMISSIONS:
            names = self.subscriptions.get(app_id, {})
            return {"boxes": [{"name": b64(name)} for name in names]}
        return super().application_boxes(app_id, *args, **kwargs)

    def application_box_by_name(self, app_id, name, *args, **kwargs):
        if app_id in SUBSCRIPTION_PERMISSIONS:
            return {"value": b64(self.subscriptions[app_id][name])}
        return super().application_box_by_name(app_id, name, *args, **kwargs)


class Dapp:
    """One deployment: its accounts, and calls built by hand to allow malformed ones."""

    def __init__(self, algorand, funding=2_000_000):
        self.algorand, self.algod = algorand, algorand.client.algod
        self.creator, self.writer, self.stranger = (self.account() for _ in range(3))
        self.teal = helpers.fill_writer(
            (ARTIFACTS / "PermissionDApp.approval.teal").read_bytes(),
            self.writer.address,
        )
        compiled = self.algod.compile(self.teal.decode(), source_map=True)
        self.source_map = SourceMap(compiled["sourcemap"])
        self.program = base64.b64decode(compiled["result"])
        self.clear = helpers.compile_program(
            self.algod, (ARTIFACTS / "PermissionDApp.clear.teal").read_bytes()
        )
        self.app_id = self.create(self.program)
        self.address = get_application_address(self.app_id)
        if funding:
            self.pay(self.creator, self.address, funding)

    def account(self, amount=20_000_000):
        account = self.algorand.account.random()
        self.pay(dispenser(self.algorand), account.address, amount)
        return account

    def create(self, program):
        spec = helpers.read_json(ARTIFACTS / "PermissionDApp.arc56.json")
        return network.create_app(
            self.algod, self.creator.private_key, program, self.clear, spec
        )[0]

    # transactions
    def send(self, account, txn):
        txid = self.algod.send_transaction(txn.sign(account.private_key))
        return transaction.wait_for_confirmation(self.algod, txid, 4)

    def pay(self, account, receiver, amount):
        params = self.algod.suggested_params()
        self.send(
            account,
            transaction.PaymentTxn(
                account.address, params, receiver, amount, note=os.urandom(8)
            ),
        )

    def txn(self, address, *args, names=(), complete=OnComplete.NoOpOC, **kwargs):
        return transaction.ApplicationCallTxn(
            address,
            self.algod.suggested_params(),
            kwargs.pop("app_id", self.app_id),
            complete,
            app_args=list(args),
            boxes=[(self.app_id, name) for name in names],
            note=os.urandom(8),
            **kwargs,
        )

    def call(self, account, *args, **kwargs):
        return self.send(account, self.txn(account.address, *args, **kwargs))

    def write_args(self, address, text):
        text = text.encode() if isinstance(text, str) else text
        return (WRITE, arg(decode_address(address)), arg(text))

    def write(self, account, address, text, references=1):
        names = [decode_address(address)] * references  # each adds to the I/O budget
        return self.call(account, *self.write_args(address, text), names=names)

    def delete_box(self, account, address):
        name = decode_address(address)
        return self.call(account, DELETE, arg(name), names=[name])

    def update(self, account, program):
        return self.call(
            account,
            complete=OnComplete.UpdateApplicationOC,
            approval_program=program,
            clear_program=self.clear,
        )

    def simulate(self, *txns):
        """Evaluate a group without signatures; nothing is written."""
        if len(txns) > 1:
            transaction.assign_group_id(txns)
        group = SimulateRequestTransactionGroup(
            txns=[transaction.SignedTransaction(txn, None) for txn in txns]
        )
        return self.algod.simulate_transactions(
            SimulateRequest(txn_groups=[group], allow_empty_signatures=True)
        )["txn-groups"][0]

    # what the chain says
    def box(self, address):
        try:
            found = self.algod.application_box_by_name(
                self.app_id, decode_address(address)
            )
        except AlgodHTTPError:
            return None
        return base64.b64decode(found["value"]).decode()

    def votes(self, address):
        name = decode_address(address)
        info = self.call(self.stranger, VOTES_OF, name, names=[name])
        return int.from_bytes(base64.b64decode(info["logs"][0])[4:], "big")

    def balance(self):
        info = self.algod.account_info(self.address)
        return info["amount"], info["min-balance"]

    def deployed(self):
        params = self.algod.application_info(self.app_id)["params"]
        return base64.b64decode(params["approval-program"])

    # refusals
    def reason(self, error):
        """The failed line of TEAL, with the assert's message, and the opcodes before it."""
        found = re.search(r"pc=(\d+), opcodes=(.*)", str(error))
        if not found:
            return str(error)
        line = self.source_map.get_line_for_pc(int(found[1]))
        return f"{self.teal.decode().splitlines()[line].strip()} [{found[2]}]"

    @contextmanager
    def refuses(self, *reasons):
        with pytest.raises(AlgodHTTPError) as caught:
            yield
        reason = self.reason(caught.value)
        assert any(text in reason for text in reasons), reason

    # the project's scripts, pointed at this node
    def environment(self):
        host = f"{os.environ['ALGOD_SERVER']}:{os.environ['ALGOD_PORT']}"
        values = {"algod_token_mainnet": os.environ["ALGOD_TOKEN"]}
        values["algod_address_mainnet"] = host
        for role in ("creator", "writer"):
            account = getattr(self, role)
            values[f"{role}_mainnet_address"] = account.address
            values[f"{role}_mainnet_mnemonic"] = from_private_key(account.private_key)
        return values

    @contextmanager
    def scripts(self, module, client):
        """The project's `module`, with this node and app in place of Mainnet's."""
        with (
            mock.patch.object(module, "environment_variables", self.environment),
            mock.patch.object(module, "permission_dapp_id", lambda network: self.app_id),
            mock.patch.object(module, "AlgodClient", client),
        ):
            yield

    def run_updater(self, subscriptions=None):
        """One cycle of the service that writes the boxes."""
        with (
            mock.patch.object(Node, "subscriptions", subscriptions or {}),
            self.scripts(foundation, Node),
        ):
            foundation.check_and_update_permission_dapp_boxes(network="mainnet")

    def run_update_app(self, client=AlgodClient):
        """The project's update of the deployed program."""
        with self.scripts(deploy, client):
            return deploy.update_app(network="mainnet")
