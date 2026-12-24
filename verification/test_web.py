"""What the website does with the numbers in a box, and with an error (run-web.sh).

A test named `weakness` passes while the weakness is real. One named `refused` with a finding
in its name was the test that showed it, turned round after the fix.
The models and the update loop are the website's. The node is a stand-in: nothing goes to a
network, and no .env is read.
"""

import base64
import subprocess
import sys

import pytest
from algosdk.encoding import encode_address
from algosdk.error import AlgodHTTPError
from core.permission_providers import permissiondapp
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from permissiondapp.dapp import helpers

pytestmark = pytest.mark.django_db
SEAT, OTHER = (encode_address(bytes([number]) * 32) for number in (7, 8))
VOTES, TIER = 7_298_923, 23_299_689_438  # a seat's votes, and Asastatser's permission
WORDS = "the writer's words"

# The website's own loop, without its waits and its log file. Subtopia's node answers with
# the error, or the box, of the first cycle only. The tenth cycle asks the loop to end.
UPDATER = """
import base64, logging, os, signal, sys
from unittest import mock
import django
django.setup()
from algosdk.error import AlgodHTTPError, WrongKeyBytesLengthError
from core.permission_providers import updater
from permissiondapp.dapp.network import fetch_subscriptions_from_boxes

first = {
    "refused": {"side_effect": AlgodHTTPError("refused", 400)},
    "discount": {"return_value": {"boxes": [{"name": base64.b64encode(b"b_d").decode()}]}},
    # like many of the SDK's errors, it can't be rebuilt in another process
    "unsendable": {"side_effect": WrongKeyBytesLengthError()},
}[sys.argv[1]]
cycles = 0

def refresh():
    global cycles
    cycles += 1
    os.write(1, b"cycle ")
    if cycles == 10:
        os.kill(os.getppid(), signal.SIGTERM)
    node = mock.Mock()
    node.application_boxes.configure_mock(**(first if cycles == 1 else {"return_value": {"boxes": []}}))
    node.application_box_by_name.return_value = {"value": base64.b64encode(bytes(45)).decode()}
    fetch_subscriptions_from_boxes(node)

updater.PERMISSIONS_TTL = 0
updater.create_multiprocess_logger = lambda *args, **kwargs: logging.getLogger("updater")
updater.get_permission_provider = lambda: mock.Mock(refresh=refresh)
updater.run_permissions_update()
"""


def box(votes, permission):
    raw = b"".join(number.to_bytes(8, "big") for number in (votes, permission, 0, 0, 0, 0))
    return {"value": base64.b64encode(base64.b64encode(raw)).decode()}


@pytest.fixture()
def chain(monkeypatch):
    """The Permission dApp's boxes, {address: the node's answer}."""
    boxes = {}

    class Node:
        def __init__(self, *args):
            pass

        def application_box_by_name(self, app_id, name):
            if (address := encode_address(name)) in boxes:
                return boxes[address]
            raise AlgodHTTPError("box not found", 404)

    monkeypatch.setattr(permissiondapp, "AlgodClient", Node)
    monkeypatch.setattr(helpers, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("ALGOD_ADDRESS_MAINNET", "http://node.invalid")
    monkeypatch.setenv("WRITER_MAINNET_MNEMONIC", WORDS)
    return boxes


@pytest.fixture()
def governor():
    user = get_user_model().objects.create(username="governor", email="g@example.com")
    user.set_password("password")
    user.save()
    user.profile.address = SEAT
    user.profile.authorized = "PROOF"
    user.profile.save()
    return user


def sign_in(user):
    """The sign-in page's answer, and the profile afterwards."""
    data = {"login": user.username, "password": "password"}
    response = Client(raise_request_exception=False).post("/accounts/login/", data)
    return response.status_code, type(user.profile).objects.get(pk=user.profile.pk)


def updater(first, seconds=20):
    """How many cycles the website's updater makes after `first`, whether it ended, its errors."""
    command = [sys.executable, "-B", "-c", UPDATER, first]
    try:
        done = subprocess.run(command, capture_output=True, timeout=seconds)
    except subprocess.TimeoutExpired as stuck:
        return stuck.stdout.count(b"cycle"), False, stuck.stderr.decode()
    return done.stdout.count(b"cycle"), done.returncode == 0, done.stderr.decode()


def test_works_the_updater_goes_on_after_a_refused_call():
    cycles, ended, errors = updater("refused")
    assert (cycles, ended) == (10, True)
    assert "AlgodHTTPError: refused" in errors, "and it's logged"


def test_refused_P3_an_error_that_cannot_be_sent_hanging_the_updater():
    """It's logged in the second process, where it happened."""
    cycles, ended, errors = updater("unsendable")
    assert (cycles, ended) == (10, True)
    assert "WrongKeyBytesLengthError: key length in bytes must be 32" in errors


def test_refused_P3_a_discount_causing_an_error():
    cycles, ended, errors = updater("discount")
    assert (cycles, ended) == (10, True) and "Error" not in errors


def test_works_signing_in_brings_votes_and_permission(chain, governor):
    chain[SEAT] = box(VOTES, TIER)
    status, profile = sign_in(governor)
    assert (status, profile.votes, profile.permission) == (302, VOTES, TIER)


def test_refused_P9_signing_in_loading_the_writers_words(chain, governor, monkeypatch):
    """The website uses its own setting for the node, and never reads the dApp's .env."""
    loaded, nodes = [], []
    monkeypatch.setattr(helpers, "load_dotenv", lambda *args, **kwargs: loaded.append(args))
    monkeypatch.setattr(settings, "ALGOD_URL", "http://ours.invalid")
    node = permissiondapp.AlgodClient
    monkeypatch.setattr(
        permissiondapp, "AlgodClient", lambda *args: nodes.append(args) or node(*args)
    )
    chain[SEAT] = box(VOTES, TIER)
    assert sign_in(governor)[0] == 302
    assert loaded == [] and {address for _, address in nodes} == {"http://ours.invalid"}


@pytest.mark.django_db(transaction=True)  # an error in the database would need it
@pytest.mark.parametrize("permission", [2**63 - 1, 2**63, 2**64 - 1])
def test_refused_P10_a_large_permission_stopping_a_sign_in(chain, governor, permission):
    """The database's column holds less than a uint64: larger numbers are cut to its limit."""
    chain[SEAT] = box(permission, permission)
    status, profile = sign_in(governor)
    assert (status, profile.permission, profile.votes) == (302, 2**63 - 1, 2**63 - 1)


def test_works_a_seat_that_is_gone_keeps_votes_and_permission(chain, governor):
    """On purpose: a wrong answer must not take away what a governor has (P11)."""
    chain[SEAT] = box(VOTES, TIER)
    sign_in(governor)
    del chain[SEAT]
    status, profile = sign_in(governor)
    assert (status, profile.votes, profile.permission) == (302, VOTES, TIER)


def test_refused_P11_votes_of_the_address_before_blocking_a_subscription(chain, governor):
    chain[SEAT] = box(VOTES, TIER)
    sign_in(governor)
    profile = type(governor.profile).objects.get(pk=governor.profile.pk)
    profile.address = OTHER
    profile.save()
    chain[OTHER] = box(0, TIER)  # no seat, a paid subscription
    assert profile.update_authorized("PROOF")
    status, profile = sign_in(governor)
    assert (status, profile.votes, profile.permission) == (302, 0, TIER)
