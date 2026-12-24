#!/usr/bin/env python3
"""Are the votes on chain the ones the DAO published? Needs algosdk.

    PERMISSION_DAPP=/path/to/permission-dapp python3 verify-votes.py

Compares the boxes with the project's files (dapp/DAO), and those with the updates in
https://github.com/asastats/dao-discussion/discussions. Prints amounts, no names.
"""

import collections
import itertools
import json
import os
import re
import sys
from decimal import Decimal
from functools import cache
from html.parser import HTMLParser
from pathlib import Path

from public import counts, decode, fetch, finish, holds, line, note, seats, still_open

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("PERMISSION_DAPP", HERE / "../../frontend/website/permissiondapp"))
sys.path.insert(0, str(ROOT.resolve() / "dapp"))
from configuration import DAO_DISCUSSIONS_DOCS, MERGED_ACCOUNTS  # noqa: E402
from foundation import _load_and_parse_foundation_data  # noqa: E402

UPDATES = (6, 9, 12, 13, 14, 16, 17, 18, 19)
# the list the boxes were written with; update-5 has no seats and was removed since then
WRITTEN_WITH = ("open-letter-1", "update-5", *(f"update-{number}" for number in UPDATES))
PAGE = "https://github.com/asastats/dao-discussion/discussions/{}"
WIKI = "https://github.com/asastats/channel/wiki/Governors"
WORDS = "One Two Three Four Five Six Seven Eight Nine Ten".split()
SEAT = re.compile(r"(?!An amount|The)(.{1,80}?) ([\d,]+) (?:ASASTATS|votes)")
SEVERAL = re.compile(  # "Two members of ... 500,000 ASASTATS will be allocated to each governor seat"
    rf"({'|'.join(WORDS)}) members? .*?([\d,]+) ASASTATS will be allocated to (?:each|the) governor(?:'s)? seat"
)


def allocations(name):
    path = ROOT / "dapp/DAO" / name / "allocations.json"
    rows = json.loads(path.read_text(), parse_float=Decimal) if path.exists() else {}
    return {address: Decimal(amount) for address, amount in rows.items()}


def size(rows):
    return f"{len(rows)} seats, {sum(rows.values()):,.0f} votes"


def expected():
    """What the files give, exactly: {address: [(micro-votes, document's number)]}."""
    found = collections.defaultdict(list)
    for index, name in enumerate(WRITTEN_WITH, 1):
        rows = allocations(name)
        merged = {MERGED_ACCOUNTS.get(address, address) for address in rows}
        assert len(merged) == len(rows), f"{name}: two addresses of one merged pair"
        for address, amount in rows.items():
            found[MERGED_ACCOUNTS.get(address, address)].append((int(amount * 10**6), index))
    return found


def written_today():
    """The same by the project's own code, with today's list of documents."""
    data = collections.defaultdict(list)
    _load_and_parse_foundation_data(data, DAO_DISCUSSIONS_DOCS)
    return {address: list(zip(row[::2], row[1::2])) for address, row in data.items()}


class Text(HTMLParser):
    """The page's visible text, one line per block."""

    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in ("script", "style", "svg", "template")
        self.parts.append("\n" if tag in ("tr", "p", "li", "br", "div", "pre") else "")

    def handle_endtag(self, tag):
        self.hidden -= tag in ("script", "style", "svg", "template") and self.hidden > 0

    def handle_data(self, data):
        self.parts.append("" if self.hidden else data)


@cache
def lines(url):
    page = Text()
    page.feed(fetch(url).decode())
    return [row.strip() for row in re.sub(r"[ \t]+", " ", "".join(page.parts)).splitlines()]


def published(number):
    """The seats on the discussion's page: [(name or address, votes)]."""
    rows = []
    for row in lines(PAGE.format(number)):
        if found := SEAT.fullmatch(row):
            rows.append((found[1], int(found[2].replace(",", ""))))
        elif found := SEVERAL.match(row):
            amount = int(found[2].replace(",", ""))
            rows += [(f"seat {i} {row}", amount) for i in range(WORDS.index(found[1]) + 1)]
    return rows


def not_yet_allocated():
    """The wiki's seats that wait for their votes: {"Update 2022-12-24" or "Open Letter": seats}."""
    rows = [row for row in lines(WIKI) if row]
    found = collections.Counter()
    for start, row in enumerate(rows, 1):
        if "not yet been allocated" in row:
            listed = itertools.takewhile(lambda row: " / " in row, rows[start:])
            found.update(row.rsplit(" / ", 1)[1] for row in listed)
    return found


print("The boxes and the project's files")
held = {a: papers for a, (_, papers) in ((a, decode(t)) for a, t in seats("mainnet").items()) if papers}
files = expected()
holds("the seats with votes are the seats in the files", set(held) == set(files), len(held))
exact = sum(held[address] == files[address] for address in held)
near = sum(
    [number for _, number in held[a]] == [number for _, number in files[a]]
    and all(0 <= file - box <= 1 for (box, _), (file, _) in zip(held[a], files[a]))
    for a in held
)
holds(
    "every seat has its documents' amounts, at most 0.000001 less",
    near == len(held),
    f"{exact} equal, {near - exact} less",
)
holds(
    "and no seat loses a whole vote by that (P12)",
    all(
        sum(amount for amount, _ in held[a]) // 10**6 == sum(amount for amount, _ in files[a]) // 10**6
        for a in held
    ),
)
total = sum(amount for papers in held.values() for amount, _ in papers)
note(f"{total / 10**6:,.6f} votes")
moved = [v for name in WRITTEN_WITH for a, v in allocations(name).items() if a in MERGED_ACCOUNTS]
note(
    f"{len(moved)} amounts, {sum(moved):,.0f} votes, are at another address than the files':"
    f" {len(MERGED_ACCOUNTS)} merged accounts, the project's word"
)
today = written_today()
same = sum(held[address] == today[address] for address in held)
still_open(
    "P1 today's code would write other documents than the chain has",
    same < len(held),
    f"{same} of {len(held)} seats would be the same",
)

print("The files and the DAO's public updates")
covered, waiting = 0, not_yet_allocated()
for number in UPDATES:
    rows, file = published(number), allocations(f"update-{number}")
    by_name = collections.Counter()
    for name, amount in rows:
        by_name[name.split("@")[-1].lower()] += amount  # "First Writer @name", "@name", "name"
    if not rows:
        line("SKIP", f"update {number}: the page gives no amount for each seat", size(file))
        continue
    covered += sum(file.values())
    page = collections.Counter(by_name.values())
    ours = collections.Counter(int(amount.to_integral_value()) for amount in file.values())
    missing, extra = sorted((page - ours).elements()), sorted((ours - page).elements())
    # an amount published without its decimals, some rounded and some cut
    for amount in extra[:]:
        close = next((other for other in missing if abs(other - amount) == 1), None)
        if close is not None:
            missing.remove(close)
            extra.remove(amount)
    holds(f"update {number}: every seat in the file was published", not extra, f"{len(file)} seats")
    if missing:
        titles = (re.search(r"Governor Seats Update (\S+)", row) for row in lines(PAGE.format(number)))
        date = next(title[1] for title in titles if title)
        holds(
            f"update {number}: a seat that isn't on chain is one the project's wiki has as waiting",
            len(missing) == waiting[f"Update {date}"],
            ", ".join(f"{amount:,}" for amount in missing),
        )
    addressed = {name: amount for name, amount in rows if re.fullmatch("[A-Z2-7]{58}", name)}
    if addressed:
        holds(
            f"update {number}: and has the published address, where one was given",
            all(abs(file.get(a, -9) - amount) < 1 for a, amount in addressed.items()),
            f"{len(addressed)} amounts, {sum(addressed.values()):,} votes",
        )
line("SKIP", "open letter: the page gives no amount for each seat", size(allocations("open-letter-1")))
note(f"seats the wiki has as waiting: {sum(waiting.values())}, {waiting['Open Letter']} of them the open letter's")
everything = sum(sum(allocations(name).values()) for name in DAO_DISCUSSIONS_DOCS)
note(f"{covered:,.0f} of {everything:,.0f} votes were compared with a published amount")
assert counts["PASS"] > 9, "GitHub's pages changed: nothing was compared"
sys.exit(finish())
