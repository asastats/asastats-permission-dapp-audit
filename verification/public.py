"""Reading the public networks, for verify-chain.py and verify-votes.py. Nothing is sent."""

import base64
import json
import time
import urllib.request

from algosdk.encoding import encode_address
from algosdk.logic import get_application_address

APPS = {"mainnet": 3647489997, "testnet": 750094865}
counts = {"PASS": 0, "FAIL": 0, "SKIP": 0, "OPEN": 0, "FIXED": 0}


def line(result, label, detail=""):
    counts[result] += 1
    print(f"  {result:5} {label}{f'  [{detail}]' if detail != '' else ''}")


def holds(label, condition, detail=""):
    line("PASS" if condition else "FAIL", label, detail)


def still_open(label, condition, detail=""):
    line("OPEN" if condition else "FIXED", label, detail)


def note(text):
    print(f"        {text}")


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "audit"})
    for wait in (2, 5, 15, 30, None):  # public nodes refuse and time out now and then
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except OSError as error:
            if wait is None or getattr(error, "code", 500) in (400, 404):
                raise
            time.sleep(wait)


def get(host, path):
    return json.loads(fetch(f"https://{host}.4160.nodely.dev{path}"))


def pages(host, path, key):
    rows, token = [], ""
    while True:
        page = get(host, path + (f"&next={token}" if token else ""))
        rows += page[key]
        token = page.get("next-token")
        if not token or not page[key]:
            return rows


def account(network, address):
    return get(f"{network}-api", f"/v2/accounts/{address}?exclude=all")


def boxes(network, app_id):
    """All boxes, {name: value}, and whether the application's account counts as many."""
    rows = pages(f"{network}-api", f"/v2/applications/{app_id}/boxes?include=values&max=1000", "boxes")
    address = get_application_address(app_id)
    total = get(f"{network}-idx", f"/v2/accounts/{address}?exclude=all")["account"]["total-boxes"]
    found = {base64.b64decode(r["name"]): base64.b64decode(r["value"]) for r in rows}
    return found, len(found) == total


def seats(network):
    """The Permission dApp's boxes, {address: text}."""
    found, complete = boxes(network, APPS[network])
    assert complete, "the node didn't list every box"
    return {encode_address(name): value.decode() for name, value in found.items()}


def decode(text):
    """The six numbers, and the documents as (micro-votes, number)."""
    raw = base64.b64decode(text, validate=True)
    numbers = [int.from_bytes(raw[i : i + 8], "big") for i in range(0, 48, 8)]
    assert (len(raw) - 48) % 9 == 0, "half a document"
    papers = [raw[i : i + 9] for i in range(48, len(raw), 9)]
    return numbers, [(int.from_bytes(paper[:8], "big"), paper[8]) for paper in papers]


def finish():
    print(", ".join(f"{name} {count}" for name, count in counts.items() if count))
    return 1 if counts["FAIL"] else 0
