#!/usr/bin/env python3
"""What is deployed, who changed it, and what its boxes hold. Needs algosdk.

    python3 verify-chain.py

Reads public nodes. Nothing is signed or sent: the calls under "simulated" are evaluated
by a node, unsigned, on the real program and boxes, and the result is thrown away. So are
those about Subtopia's programs.
"""

import base64
import collections
import hashlib
import sys
import time
from functools import cache

from algosdk import transaction
from algosdk.abi import Method
from algosdk.encoding import decode_address, encode_address
from algosdk.logic import get_application_address
from algosdk.v2client.algod import AlgodClient
from algosdk.v2client.models import SimulateRequest, SimulateRequestTransactionGroup
from public import APPS, account, boxes, decode, finish, get, holds, note, pages, seats, still_open

# the approval program with 32 zero bytes where the writer's address goes
PROGRAM = "a0d52e9b3b51f3baa57e10e5b937f9b9371d99292c7d08555494dba2d1e85eca"
CLEAR = "0b810143"  # it only approves
WRITER_AT = bytes.fromhex("260120")  # bytecblock, one constant of 32 bytes
WRITE = Method.from_signature("write_box(byte[],string)void").get_selector()
DELETE = Method.from_signature("delete_box(byte[])void").get_selector()
VOTES_OF = Method.from_signature("votes_of(address)uint64").get_selector()
VOTING_APPS = {"mainnet": 3822542875, "testnet": 781319850}
OLDER_APP = 2685515413  # the Permission dApp before this one
UNUSED_APP = 3647481242
ASASTATS = 393537671
BOX_COST = 2_500 + 400 * (32 + 64)
NOOP = transaction.OnComplete.NoOpOC
# itxn_begin; TypeEnum: pay; CloseRemainderTo: txn Sender; itxn_submit; pushint 1
PAYS_OUT = bytes.fromhex("0bb18101b2103100b209b38101")
TIERS = {  # Subtopia's application: name, amount, permission, as configuration.py has them
    2685642641: ("Intro", 2_500_000_000, 2_329_968_943),
    2685654686: ("Asastatser", 18_000_000_000, 23_299_689_438),
    2685656754: ("Professional", 38_000_000_000, 258_885_438_200),
    2685660411: ("Cluster", 500_000_000_000, 3_236_067_977_500),
}
LOCKER = 2685642355  # Subtopia's: holds what subscribers paid, for its manager to take out
WITHDRAW = bytes.fromhex("b4e0f30a")  # the locker's method; its signature isn't published there
DISCOUNT = Method.from_signature("create_discount(uint64,uint64,uint64,pay)void").get_selector()
DISCOUNT_COST = 2_500 + 400 * (len(b"b_d") + 45)
PRICE = Method.from_signature("update_price(uint64)void").get_selector()
LIFECYCLE = Method.from_signature("update_lifecycle(uint64)void").get_selector()
ALGOD = AlgodClient("", "https://mainnet-api.4160.nodely.dev", headers={"User-Agent": "audit"})


def arg(raw):
    return len(raw).to_bytes(2, "big") + raw


def split(program):
    """The writer compiled in, and the hash of the program without it."""
    start = program.find(WRITER_AT) + len(WRITER_AT)
    rest = program[:start] + bytes(32) + program[start + 32 :]
    return encode_address(program[start : start + 32]), hashlib.sha256(rest).hexdigest()


@cache
def signer(network, address):
    return account(network, address).get("auth-addr") or address


def evaluate(*txns, key=None):
    """What a Mainnet node says of a group, as if `key` or the right key had signed it.

    Nothing is signed, sent or kept.
    """
    if len(txns) > 1:
        transaction.assign_group_id(txns)
    keys = [key or signer("mainnet", txn.sender) for txn in txns]
    signed = [
        transaction.SignedTransaction(txn, None, key if key != txn.sender else None)
        for txn, key in zip(txns, keys)
    ]
    request = SimulateRequest(
        txn_groups=[SimulateRequestTransactionGroup(txns=signed)], allow_empty_signatures=True
    )
    time.sleep(0.3)
    return ALGOD.simulate_transactions(request)["txn-groups"][0]


@cache
def calls(network, app_id):
    """Every call of the application, inner ones too, in order: (transaction, call)."""
    rows = pages(f"{network}-idx", f"/v2/transactions?application-id={app_id}&limit=1000", "transactions")
    rows.sort(key=lambda row: (row["confirmed-round"], row["intra-round-offset"]))
    found = []

    def collect(row):
        call = row.get("application-transaction")
        if call and app_id in (call.get("application-id"), row.get("created-application-index")):
            found.append((row, call))
        for inner in row.get("inner-txns", []):
            collect(inner)

    for row in rows:
        collect(row)
    return found


def replay(history, creator, writer):
    """Apply every write and delete from the start. Return the boxes and what happened."""
    state, votes_changed = {}, []
    who = collections.Counter()
    for row, call in history:
        args = [base64.b64decode(item) for item in call.get("application-args") or []]
        kind = {WRITE: "write", DELETE: "delete"}.get(args[0] if args else b"")
        if call["on-completion"] in ("update", "delete"):
            kind = f"{call['on-completion']} of the application"
        if kind is None:
            continue
        who[kind, {creator: "creator", writer: "writer"}.get(row["sender"], row["sender"])] += 1
        if kind not in ("write", "delete"):
            continue
        name = encode_address(args[1][2:34])
        if kind == "delete":
            state.pop(name, None)
            continue
        text = args[2][2:].decode("latin1")
        if name in state:
            (old, old_papers), (new, new_papers) = decode(state[name]), decode(text)
            if (old[0], old_papers) != (new[0], new_papers):
                votes_changed.append(row["id"])
        state[name] = text
    return state, votes_changed, who


def deployed(network, app_id):
    params = get(f"{network}-api", f"/v2/applications/{app_id}")["params"]
    writer, digest = split(base64.b64decode(params["approval-program"]))
    creator = params["creator"]
    holds(
        "the deployed program is the audited one, with a writer in it",
        digest == PROGRAM and params.get("extra-program-pages", 0) == 0,
        f"{digest[:16]}, writer {writer[:8]}…",
    )
    clear = base64.b64decode(params["clear-state-program"]).hex()
    holds("its clear program only approves", clear == CLEAR)
    keys = {role: signer(network, who) for role, who in (("creator", creator), ("writer", writer))}
    holds(
        "the creator and the writer sign with different keys",
        keys["creator"] != keys["writer"],
        f"creator {creator[:8]}… signs with {keys['creator'][:8]}…",
    )
    voting = get(f"{network}-api", f"/v2/applications/{VOTING_APPS[network]}")["params"]["creator"]
    still_open(
        "one key is this app's creator and the Voting dApp's admin (V1 of that audit)",
        signer(network, voting) == keys["creator"],
    )
    history = calls(network, app_id)
    updates = sum(call["on-completion"] == "update" for _, call in history)
    holds(
        "every update was found: as many as the application counts",
        updates == params.get("version", 0),
        f"{updates} updates in {len(history)} calls",
    )
    state, votes_changed, who = replay(history, creator, writer)
    holds(
        "only the creator and the writer ever changed anything",
        {sender for _, sender in who} <= {"creator", "writer"},
        ", ".join(f"{count} {kind} by the {sender}" for (kind, sender), count in sorted(who.items())),
    )
    held = seats(network)
    holds("replaying every write gives today's boxes, byte for byte", state == held, len(held))
    rows = {address: decode(text) for address, text in held.items()}
    totals = {address: sum(amount for amount, _ in papers) for address, (_, papers) in rows.items()}
    holds(
        "in every box votes are the whole part of its documents' sum",
        all(numbers[0] == totals[a] // 10**6 for a, (numbers, _) in rows.items()),
        f"{sum(n[0] > 0 for n, _ in rows.values())} seats, {sum(n[0] for n, _ in rows.values()):,} votes",
    )
    holds(
        "and permission is documents + subscription + staking",
        all(n[1] == totals[a] + n[3] + n[5] for a, (n, _) in rows.items()),
    )
    holds("nobody has staking values", not any(n[4] or n[5] for n, _ in rows.values()))
    longest = max(len(papers) for _, papers in rows.values())
    holds("no seat has more than the 15 documents the scripts read (P8)", longest <= 15, longest)
    return creator, writer, voting, held, rows, votes_changed


def unused_app(creator, app_id):
    """The same creator's other app, from minutes before this one."""
    history, first = calls("mainnet", UNUSED_APP), calls("mainnet", app_id)[0][0]
    left = account("mainnet", get_application_address(UNUSED_APP))["amount"]
    minutes = (first["round-time"] - history[0][0]["round-time"]) / 60
    still_open(
        "P7 this creator has an app that was never called and has ALGO",
        len(history) == 1 and history[0][0]["sender"] == creator and left > 0,
        f"{UNUSED_APP}, {left / 1e6:g} ALGO, {minutes:.0f} minutes older",
    )
    params = ALGOD.suggested_params()
    params.flat_fee, params.fee = True, 3_000
    paid = evaluate(
        transaction.ApplicationUpdateTxn(
            creator, params, UNUSED_APP, PAYS_OUT, bytes.fromhex(CLEAR)
        ),
        transaction.ApplicationCallTxn(creator, params, UNUSED_APP, NOOP),
    )
    if "failure-message" not in paid:
        back = paid["txn-results"][1]["txn-result"]["inner-txns"][0]["closing-amount"]
        note(f"its creator can take {back / 1e6:g} ALGO back, with an update and a call")


def simulated(app_id, creator, writer, stranger, held, rows):
    """The real program and boxes."""
    params = ALGOD.suggested_params()

    def run(*requests):
        txns = [
            transaction.ApplicationCallTxn(
                sender,
                params,
                app_id,
                complete,
                app_args=list(args),
                boxes=[(app_id, name) for name in ([decode_address(seat)] if seat else [])],
                note=str(index).encode(),
                **programs,
            )
            for index, (sender, complete, args, seat, programs) in enumerate(requests)
        ]
        return evaluate(*txns)

    def write(sender, seat, numbers, papers):
        raw = b"".join(n.to_bytes(8, "big") for n in numbers)
        raw += b"".join(amount.to_bytes(8, "big") + bytes([number]) for amount, number in papers)
        text = base64.b64encode(raw)
        return run((sender, NOOP, (WRITE, arg(decode_address(seat)), arg(text)), seat, {}))

    addresses, answers = sorted(held), {}
    for start in range(0, len(addresses), 16):
        part = addresses[start : start + 16]
        group = run(*((writer, NOOP, (VOTES_OF, decode_address(a)), a, {}) for a in part))
        for address, result in zip(part, group["txn-results"]):
            log = base64.b64decode(result["txn-result"]["logs"][0])
            answers[address] = int.from_bytes(log[4:], "big")
    holds(
        "votes_of gives the votes in the box, for every box",
        answers == {address: numbers[0] for address, (numbers, _) in rows.items()},
        len(answers),
    )
    seat = max(rows, key=lambda address: len(rows[address][1]))
    numbers, papers = rows[seat]
    more, less = [numbers[0] + 1] + numbers[1:], [0] + numbers[1:]
    other = [numbers[0], numbers[1] + 1] + numbers[2:]
    longer = papers + [(10**6, 12)]
    refused = {
        "the writer: one vote more": write(writer, seat, more, papers),
        "the writer: no votes": write(writer, seat, less, papers),
        "the writer: another document": write(writer, seat, numbers, longer),
        "the writer: no documents": write(writer, seat, numbers, []),
        "a stranger: the same text": write(stranger, seat, numbers, papers),
        "the writer: delete a box": run(
            (writer, NOOP, (DELETE, arg(decode_address(seat))), seat, {})
        ),
    }
    for complete, name in (
        (transaction.OnComplete.UpdateApplicationOC, "update"),
        (transaction.OnComplete.DeleteApplicationOC, "delete"),
    ):
        programs = {}
        if name == "update":
            programs = dict.fromkeys(("approval_program", "clear_program"), bytes.fromhex(CLEAR))
        for sender, who in ((writer, "the writer"), (stranger, "a stranger")):
            refused[f"{who}: {name} the application"] = run((sender, complete, (), None, programs))
    for label, group in refused.items():
        message = group.get("failure-message", "")
        holds(f"refused: {label}", "logic eval error: assert failed" in message)
    allowed = {
        "the writer: another permission (that is its work)": write(writer, seat, other, papers),
        "the creator: one vote more": write(creator, seat, more, papers),
        "P4 the creator: delete the application": run(
            (creator, transaction.OnComplete.DeleteApplicationOC, (), None, {})
        ),
    }
    for label, group in allowed.items():
        accepted = "failure-message" not in group
        (still_open if label.startswith("P4") else holds)(f"accepted: {label}", accepted)


def subscriptions(rows):
    now, active, records = time.time(), {}, 0
    names = set()
    for tier, (_, amount, permission) in TIERS.items():
        found, complete = boxes("mainnet", tier)
        assert complete, "the node didn't list every box"
        for name, value in found.items():
            names.add(name)
            records += 1
            end = int.from_bytes(value[24:32], "big")
            if len(name) == 32 and (end == 0 or end > now - 86_400):
                pair = active.setdefault(encode_address(name), [0, 0])
                pair[0] += amount
                pair[1] += permission
    held = {a: n[2:4] for a, (n, _) in rows.items() if n[2] or n[3]}
    holds(
        "the boxes have the subscriptions that Subtopia has, and no others",
        active == held,
        f"{len(active)} active of {records}",
    )
    holds(
        "no discount exists there now: it would stop the updates (P3)",
        all(len(name) == 32 for name in names),
    )


def subscriptions_admin(stranger):
    """The project's account on Subtopia: what it can do, and whose key signs for it."""
    params = ALGOD.suggested_params()
    params.flat_fee, params.fee = True, 2_000
    tiers = {tier: get("mainnet-api", f"/v2/applications/{tier}")["params"] for tier in TIERS}
    (admin,) = {
        encode_address(base64.b64decode(row["value"]["bytes"]))
        for tier in tiers.values()
        for row in tier["global-state"]
        if base64.b64decode(row["key"]) == b"gs_3"
    }
    (owner,) = {tier["creator"] for tier in tiers.values()}
    tier = next(iter(TIERS))

    def call(sender, app_id, *args, **kwargs):
        numbers = [arg if isinstance(arg, bytes) else arg.to_bytes(8, "big") for arg in args]
        return transaction.ApplicationCallTxn(sender, params, app_id, NOOP, app_args=numbers, **kwargs)

    def discount(sender):
        """10 % off for a day. The call may touch no box but the one it names."""
        pay = transaction.PaymentTxn(sender, params, get_application_address(tier), DISCOUNT_COST)
        return pay, call(sender, tier, DISCOUNT, 0, 10, 86_400, boxes=[(tier, b"b_d")])

    def accepted(*txns):
        return "failure-message" not in evaluate(*txns)

    def replaced(sender, app_id):
        return transaction.ApplicationUpdateTxn(sender, params, app_id, *[bytes.fromhex(CLEAR)] * 2)

    holds("a stranger can't create a discount", not accepted(*discount(stranger)))
    still_open("P3 their admin can: a box named b_d", accepted(*discount(admin)), f"{admin[:8]}…")
    key = signer("mainnet", admin)
    newer = signer("mainnet", key)
    still_open(
        "P13 a key that was taken off its own account signs for that admin",
        newer != key,
        f"{key[:8]}…, whose account signs with {newer[:8]}…",
    )
    if newer != key:
        refusal = evaluate(call(admin, tier, PRICE, 0), key=newer).get("failure-message", "")
        holds("and the key that replaced it there can't", "authorized" in refusal)
    named = get("mainnet-idx", f"/v2/accounts?auth-addr={key}&exclude=all")["accounts"]
    sent = get("mainnet-idx", f"/v2/transactions?address={admin}&address-role=sender&limit=1")
    day = time.strftime("%F", time.gmtime(sent["transactions"][0]["round-time"]))
    note(f"accounts rekeyed to it: {len(named)}; the admin last sent a transaction on {day}")
    signed = [
        row
        for address in (key, admin)
        for row in pages("mainnet-idx", f"/v2/transactions?address={address}&address-role=sender&limit=1000", "transactions")
        if (row.get("auth-addr") or row["sender"]) == key
    ]
    used = collections.Counter(
        row["application-transaction"]["application-id"] or row["created-application-index"]
        for row in signed
        if row["tx-type"] == "appl"
    )
    paid = {t["receiver"][:8] for r in signed for k, t in r.items() if k in ("payment-transaction", "asset-transfer-transaction")}
    note(f"it has signed {len(signed)} transactions: {sum(used.values())} calls, by app {dict(used.most_common())}")
    note(f"and {len(signed) - sum(used.values())} transfers, to {', '.join(sorted(paid))}")
    note(f"it can spend the admin's own {account('mainnet', admin)['amount'] / 1e6:.1f} ALGO")
    withdrawn = evaluate(call(admin, LOCKER, WITHDRAW, bytes(1), foreign_assets=[ASASTATS]))
    if "failure-message" not in withdrawn:
        moved = withdrawn["txn-results"][0]["txn-result"]["inner-txns"][0]["txn"]["txn"].get("aamt", 0)
        note(f"it can take out what subscribers pay: {moved / 1e6:,.0f} ASASTATS now")
    rows = get("mainnet-idx", f"/v2/accounts/{admin}/assets?asset-id={ASASTATS}")["assets"]
    held = sum(row["amount"] for row in rows)
    if held and accepted(transaction.AssetTransferTxn(admin, params, admin, held, ASASTATS)):
        note(f"it can send away the {held / 1e6:,.0f} ASASTATS that the account has itself")
    if accepted(call(admin, tier, PRICE, 0)) and accepted(call(admin, tier, LIFECYCLE, 1)):
        note("it can set a tier's price to 0, or close the tier to new subscribers")
    if accepted(replaced(admin, OLDER_APP)):
        info = account("mainnet", get_application_address(OLDER_APP))
        note(f"it can replace the older app {OLDER_APP}, which has {info['amount'] / 1e6:g} ALGO")
    if all(accepted(replaced(owner, app_id)) for app_id in (*TIERS, LOCKER)):
        note(f"{owner[:8]}…, Subtopia, can replace the programs of the tiers and of the payments")


for network, app_id in APPS.items():
    print(f"{network}: Permission dApp {app_id}")
    creator, writer, voting, held, rows, votes_changed = deployed(network, app_id)
    if network != "mainnet":
        continue
    holds("no seat's votes or documents changed since they were first written", not votes_changed)
    holds("largest seat fits the Voting dApp (V5 of that audit)", max(n[0] for n, _ in rows.values()) <= (2**64 - 1) // 10**6)
    info = account(network, get_application_address(app_id))
    spare = info["amount"] - info["min-balance"]
    holds("its account isn't rekeyed", "auth-addr" not in info)
    note(f"its account has {info['amount'] / 1e6} ALGO, {spare / 1e6} not locked: {spare // BOX_COST} new boxes (P3)")
    signatures = [row["signature"] for row, _ in calls(network, app_id) if row["sender"] == creator]
    still_open(
        "P5 one key is enough to sign for the creator",
        "sig" in signatures[-1],
        f"{sum('sig' in kind for kind in signatures)} of its {len(signatures)} calls",
    )
    empty = sum(not any(numbers) for numbers, _ in rows.values())
    note(f"{empty} boxes hold only zeros: subscriptions that ended (P12)")
    unused_app(creator, app_id)
    print("mainnet, simulated")
    simulated(app_id, creator, writer, voting, held, rows)
    print("mainnet, subscriptions")
    subscriptions(rows)
    subscriptions_admin(voting)
sys.exit(finish())
