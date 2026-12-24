#!/usr/bin/env python3
"""Claims about the Permission dApp's source, as commands. No node, key or network needed.

    PERMISSION_DAPP=/path/to/permission-dapp python3 verify.py

`holds` lines are properties the report relies on. `open` lines are findings: they read
OPEN while the weakness is there and FIXED once it is gone. Exit 1 only if a `holds` fails.
"""

import ast
import base64
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from contextlib import redirect_stdout
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SITE = HERE / "../../frontend/website"
ROOT = Path(os.environ.get("PERMISSION_DAPP", SITE / "permissiondapp")).resolve()
VOTING = Path(os.environ.get("VOTING_DAPP", SITE / "votingdapp")).resolve()
WEBSITE = Path(os.environ.get("WEBSITE", SITE)).resolve()
# the approval program with 32 zero bytes where the writer's address goes
PROGRAM = "a0d52e9b3b51f3baa57e10e5b937f9b9371d99292c7d08555494dba2d1e85eca"
WRITER_AT = bytes.fromhex("260120")  # bytecblock, one constant of 32 bytes
WRITER = bytes(range(32))
COUNTS = {"PASS": 0, "FAIL": 0, "SKIP": 0, "OPEN": 0, "FIXED": 0}


def line(result, label, detail=""):
    COUNTS[result] += 1
    print(f"  {result:5} {label}{f'  [{detail}]' if detail != '' else ''}")


def holds(label, condition, detail=""):
    line("PASS" if condition else "FAIL", label, detail)


def still_open(label, condition, detail=""):
    line("OPEN" if condition else "FIXED", label, detail)


def without_comments(text):
    """The instructions of a TEAL file, whatever the compiler called the module."""
    rows = (re.sub(r"\s*//.*", "", row) for row in text.splitlines())
    return [re.sub(r"inlined_(dapp\.)?contract", "inlined", row) for row in rows if row]


source = (ROOT / "dapp/contract.py").read_text()
teal = (ROOT / "dapp/artifacts/PermissionDApp.approval.teal").read_text()
code = "\n".join(without_comments(teal))
spec = json.loads((ROOT / "dapp/artifacts/PermissionDApp.arc56.json").read_text())
contract = next(
    node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)
)
functions = {n.name: n for n in contract.body if isinstance(n, ast.FunctionDef)}
methods = {
    name: [ast.unparse(statement) for statement in node.body[1:]]
    for name, node in functions.items()
    if any("method" in ast.unparse(item) for item in node.decorator_list)
}

print("Access control")
gated = {
    name
    for name, body in methods.items()
    if body and body[0].startswith("assert Txn.sender == Global.creator_address")
}
holds("six entry points", len(methods) == 6, ", ".join(methods))
holds(
    "three of them refuse anyone but the creator, before doing anything else",
    gated == {"update_application", "delete_application", "delete_box"},
    ", ".join(sorted(gated)),
)
write = methods["write_box"]
holds(
    "write_box refuses anyone but the creator and the writer, before anything else",
    write[0] == "is_creator = Txn.sender == Global.creator_address"
    and write[1].startswith(
        "assert is_creator or Txn.sender == TemplateVar[Account]('WRITER')"
    ),
)
checked = next(i for i, row in enumerate(write) if row.startswith("if not is_creator:"))
changed = next(i for i, row in enumerate(write) if "op.Box.delete" in row)
holds(
    "the writer's value is checked before the box is touched",
    "self._check_writer_value(actual_box_name, actual_value)" in write[checked]
    and checked < changed,
)
holds(
    "votes_of and create_application change nothing",
    not any("op.Box.put" in row or "op.Box.delete" in row for row in methods["votes_of"])
    and methods["create_application"] == ["pass"],
)
holds(
    "the writer is a constant of the program: no method can change it",
    len(re.findall(r"^\s*bytecblock TMPL_WRITER$", code, re.M)) == 1
    and "app_global" not in code,
)
holds(
    "a method with arguments runs only as NoOp",
    re.search(r"txn OnCompletion\n\s+!\n\s+assert", code) is not None,
)

print("What the program can do")
holds("no inner transaction: it can't send ALGO, assets or calls", "itxn" not in code)
holds("no global and no local state", not re.search(r"app_(global|local)", code))
holds(
    "it reads no balance, asset or other application",
    not re.search(r"\b(balance|min_balance|asset_\w+|app_params_get|acct_params_get)\b", code),
)
boxes = sorted(set(re.findall(r"\bbox_\w+", code)))
holds("four box instructions", boxes == ["box_del", "box_get", "box_len", "box_put"], ", ".join(boxes))

print("The compiled program")
fresh = None
if shutil.which("puyapy"):
    with tempfile.TemporaryDirectory() as folder:
        shutil.copy(ROOT / "dapp/contract.py", folder)
        subprocess.run(
            ["puyapy", "contract.py", "--out-dir", "out", "--output-bytecode"]
            + ["--template-var", f"WRITER=0x{WRITER.hex()}"],
            cwd=folder,
            capture_output=True,
            check=True,
        )
        out = Path(folder) / "out"
        fresh = (out / "PermissionDApp.approval.bin").read_bytes()
        fresh_teal = (out / "PermissionDApp.approval.teal").read_text()
        fresh_clear = (out / "PermissionDApp.clear.teal").read_text()
    digest = hashlib.sha256(fresh.replace(WRITER, bytes(32))).hexdigest()
    holds(
        "a fresh compile gives the instructions of the committed TEAL",
        without_comments(fresh_teal) == without_comments(teal),
    )
    holds(
        "and the hash the report names, with zeros for the writer",
        digest == PROGRAM,
        f"{len(fresh)} bytes, sha256 {digest}",
    )
    empty = base64.b64decode(spec["byteCode"]["approval"])
    holds(
        "the ARC-56 file has the same program, without a writer",
        empty.replace(bytes.fromhex("260100"), WRITER_AT + WRITER, 1) == fresh,
    )
    holds(
        "the clear program is the committed one",
        fresh_clear == (ROOT / "dapp/artifacts/PermissionDApp.clear.teal").read_text(),
    )
else:
    for label in ("a fresh compile", "the hash", "the ARC-56 file", "the clear program"):
        line("SKIP", label, "puyapy not installed")

build = (ROOT / ".github/workflows/build.yml").read_text()
readme = (ROOT / "README.md").read_text()
deploy_source = (ROOT / "dapp/deploy.py").read_text()
about = (ROOT / "docs/about.rst").read_text()

if not importlib.util.find_spec("algosdk"):
    line("SKIP", "copies that have to agree, and the scripts", "no algosdk")
    print(", ".join(f"{name} {count}" for name, count in COUNTS.items()))
    sys.exit(1 if COUNTS["FAIL"] else 0)

sys.path.insert(0, str(ROOT / "dapp"))
import configuration  # noqa: E402
import foundation  # noqa: E402
import helpers  # noqa: E402
import network  # noqa: E402
from algosdk.encoding import encode_address  # noqa: E402

helpers.load_dotenv = lambda *args, **kwargs: None  # never read a real .env
SEAT = encode_address(WRITER)
HELD = [35, 35_000_009, 5, 4, 0, 5, 30_000_000, 6, 5_000_000, 11]
_, CLUSTER, _ = configuration.SUBSCRIPTION_PERMISSIONS[configuration.SUBTOPIA_CLUSTER_APP_ID]


def updated(permissions, subscriptions, **write_box):
    """Run one cycle of the updater; return whose boxes it wrote, and the error if any."""
    written = mock.Mock(**write_box)
    error = None
    read = {
        "environment_variables": {},
        "AlgodClient": None,
        "box_writing_parameters": {},
        "fetch_subscriptions_from_boxes": subscriptions,
        "permission_dapp_values_from_boxes": permissions,
    }
    with (
        mock.patch.multiple(foundation, **{k: mock.Mock(return_value=v) for k, v in read.items()}),
        mock.patch.object(network, "write_box", written),
    ):
        try:
            foundation.check_and_update_permission_dapp_boxes("mainnet")
        except Exception as exception:  # noqa: BLE001 - which one is part of the output
            error = type(exception).__name__
    return [call.args[3] for call in written.call_args_list], error


print("Copies that have to agree")
starting = re.search(r"STARTING_CHARACTERS = (\d+)", source)[1]
holds(
    "the contract's 64 characters are the scripts' 48 bytes, or six numbers",
    int(starting) * 6 // 8 == configuration.MANDATORY_VALUES_SIZE == 48
    and configuration.DOCS_STARTING_POSITION * 8 == 48,
)
text = helpers.serialize_values(HELD)
holds(
    "12 characters more for each document",
    len(text) == 64 + 2 * 12 and helpers.deserialize_values_data(text) == HELD,
)
if (VOTING / "dapp/network.py").exists():
    held = mock.Mock()
    held.application_box_by_name.return_value = {"value": base64.b64encode(text.encode()).decode()}
    script = (
        "import base64, sys; from unittest import mock; from dapp.network import permission_votes;"
        "client = mock.Mock(); client.application_box_by_name.return_value ="
        " {'value': base64.b64encode(sys.argv[1].encode()).decode()};"
        "print(permission_votes(client, 1, sys.argv[2]))"
    )
    read = subprocess.run(
        [sys.executable, "-B", "-c", script, text, SEAT], cwd=VOTING, capture_output=True, text=True
    )
    holds("the Voting dApp's tally reads the same votes", read.stdout.strip() == "35", read.stderr[-90:])
    copy = (VOTING / "dapp/tests/artifacts/PermissionDApp.approval.teal").read_text()
    still_open(
        "P12 the Voting dApp is tested with an older copy of this program",
        without_comments(copy) != without_comments(teal),
    )
else:
    line("SKIP", "the Voting dApp's reading of the votes", "VOTING_DAPP not found")

print("Findings")
loaded = defaultdict(list)
foundation._load_and_parse_foundation_data(loaded, configuration.DAO_DISCUSSIONS_DOCS)
number = max(max(values[1::2]) for values in loaded.values())
still_open(
    "P1 the code gives the latest document another number than the chain (11)", number != 11, number
)
full = mock.Mock()
full.application_boxes.return_value = {"boxes": [{}]}
with (
    mock.patch.object(foundation, "environment_variables", return_value={}),
    mock.patch.object(foundation, "AlgodClient", return_value=full),
):
    try:
        foundation.prepare_and_write_data("mainnet")
        refusal = ""
    except Exception as exception:  # noqa: BLE001
        refusal = str(exception)
still_open(
    "P1 the script that reads the documents refuses an app with boxes",
    "already populated" in refusal,
    refusal,
)
wrong = {SEAT: [0, CLUSTER, 0, 0, 0, 0]}
still_open("P2 the updater leaves a permission that nothing backs", not updated(wrong, {})[0])
wrong = {SEAT: [0, CLUSTER, 18 * 10**9, CLUSTER, 0, 0]}
paid = {SEAT: [(18 * 10**9, 23_299_689_438)]}
still_open("P2 and one that isn't what the subscription gives", not updated(wrong, paid)[0])

discount = mock.Mock()
discount.application_boxes.return_value = {"boxes": [{"name": base64.b64encode(b"b_d").decode()}]}
discount.application_box_by_name.return_value = {"value": base64.b64encode(bytes(45)).decode()}
try:
    network.fetch_subscriptions_from_boxes(discount)
    stops = ""
except Exception as exception:  # noqa: BLE001
    stops = type(exception).__name__
still_open("P3 a discount created on Subtopia stops every update", bool(stops), stops)
two = {encode_address(bytes([i]) * 32): [(1, 1)] for i in (1, 2)}
expired = {SEAT: [0, CLUSTER, 5 * 10**11, CLUSTER, 0, 0]}
written, error = updated(expired, two, side_effect=[OSError, None, None])
still_open("P3 one failed write ends the cycle for everybody else", len(written) < 3, error)
still_open("P4 the application can be deleted", "delete_application" in methods)

import deploy  # noqa: E402
from algosdk.account import generate_account  # noqa: E402
from algosdk.mnemonic import from_private_key  # noqa: E402
from algosdk.transaction import SuggestedParams  # noqa: E402

key, creator = generate_account()
environment = {
    "creator_mainnet_mnemonic": from_private_key(key),
    "creator_mainnet_address": creator,
    "writer_mainnet_address": SEAT,
}


def signed_by_update_app(approval, fee):
    """What update_app signs when its node compiles to `approval`, asks for `fee` and
    confirms it all; and the last thing it says."""
    clear = base64.b64decode(spec["byteCode"]["clear"])
    node = mock.Mock()
    node.compile.side_effect = lambda source, **kwargs: {
        "result": base64.b64encode(approval if "write_box" in source else clear).decode()
    }
    node.suggested_params.return_value = SuggestedParams(
        fee, 1, 1000, base64.b64encode(bytes(32)).decode(), flat_fee=True
    )
    node.account_info.side_effect = lambda address: {"auth-addr": address}
    node.pending_transaction_info.return_value = {"confirmed-round": 1}
    node.application_info.return_value = {
        "params": {"approval-program": base64.b64encode(approval).decode()}
    }
    with (
        mock.patch.object(deploy, "environment_variables", return_value=environment),
        mock.patch.object(deploy, "AlgodClient", return_value=node),
        redirect_stdout(StringIO()) as printed,
    ):
        try:
            deploy.update_app(network="mainnet")
            said = printed.getvalue().strip().splitlines()[-1]
        except Exception as exception:  # noqa: BLE001 - which one is part of the output
            said = str(exception)
    call = node.send_transaction.call_args
    return call and call.args[0].transaction, said


anything = b"\x0b\x81\x01"  # everybody may do everything
sent, said = signed_by_update_app(anything, 1000)
still_open(
    "P6 update_app signs whatever program the node returns",
    sent is not None and sent.approval_program == anything,
    said[:36],
)
sent, said = signed_by_update_app(fresh, 5_000_000) if fresh else (None, "puyapy not installed")
if sent:
    still_open("P6 and any fee it names", sent.fee == 5_000_000, sent.fee)
else:
    line("SKIP", "P6 the fee of update_app", said)
still_open(
    "P7 the README says Testnet, the script it names creates a Mainnet application",
    "on Testnet with" in readme and 'deploy_app(network="mainnet")' in deploy_source,
)
sixteen = [0] * 6 + [1, 1] * 16
kept = len(helpers.deserialize_values_data(helpers.serialize_values(sixteen))) // 2 - 3
still_open("P8 the scripts drop the 16th document of a seat", kept != 16, f"{kept} of 16 read")

provider = WEBSITE / "core/permission_providers/permissiondapp.py"
if provider.exists():
    reads = "environment_variables()" in provider.read_text()
    with mock.patch.dict(os.environ, {"WRITER_MAINNET_MNEMONIC": "words"}):
        given = "words" in helpers.environment_variables().values()
    still_open(
        "P9 the website asks for a node's address and gets the writer's words too", reads and given
    )
else:
    line("SKIP", "P9 what the website's processes read", "WEBSITE not found")

still_open("P12 CI doesn't compile the contract", not re.search("puyapy|compile", build))
still_open("P12 the docs link the older application", "2685515413" in about)
amounts = [
    value
    for path in sorted((ROOT / "dapp/DAO").glob("*/allocations.json"))
    for value in json.loads(path.read_text(), parse_float=Decimal).values()
]
lower = sum(int(float(value) * 1_000_000) != int(value * 1_000_000) for value in amounts)
still_open(
    "P12 amounts lose their last digit on the way to the chain", lower > 0, f"{lower} of {len(amounts)}"
)

print(", ".join(f"{name} {count}" for name, count in COUNTS.items()))
sys.exit(1 if COUNTS["FAIL"] else 0)
