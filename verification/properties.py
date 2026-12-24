"""The writer's rule on generated texts, against a model written from its description.

It runs on the compiled program (run-attacks.sh): the library behind the project's unit
tests decodes base64 with Python, which accepts texts the AVM refuses.
"""

import base64
import string

import pytest
from algokit_utils import AlgorandClient
from algosdk.encoding import decode_address
from helpers import calculate_votes_and_permission, deserialize_values_data, serialize_values
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from private import U64, VOTES_OF, WRITE, Dapp, arg

ALPHABET = string.ascii_letters + string.digits + "+/"
SETTINGS = {"deadline": None, "suppress_health_check": list(HealthCheck)}

number = st.one_of(st.integers(0, 3), st.integers(0, 10**13), st.integers(0, U64))
document = st.tuples(st.integers(0, 10**13), st.integers(0, 255))
starting = st.lists(number, min_size=6, max_size=6)


def text_of(values, documents):
    return serialize_values(values + [part for pair in documents for part in pair])


def well_formed(text):
    """Six numbers and whole documents in plain base64, with the votes the documents give."""
    if len(text) < 64 or len(text) % 4 or not all(mark in ALPHABET for mark in text):
        return False
    raw = base64.b64decode(text)
    if (len(raw) - 48) % 9:
        return False
    total = sum(int.from_bytes(raw[at : at + 8], "big") for at in range(48, len(raw), 9))
    return total <= U64 and int.from_bytes(raw[:8], "big") == total // 10**6


def allowed(held, new):
    """"Bytes 8 to 48 of a box may change; `votes` and the documents have to stay."

    `held` is None for a box that doesn't exist: no votes and no documents.
    """
    if not well_formed(new):
        return False
    votes = base64.b64decode(held[:64])[:8] if held else bytes(8)
    documents = held[64:] if held else ""
    return base64.b64decode(new[:64])[:8] == votes and new[64:] == documents


@st.composite
def attempts(draw):
    """What a box holds, and what somebody tries: honest, forged or damaged."""

    def votes(documents):
        return sum(amount for amount, _ in documents) // 10**6

    documents = draw(st.lists(document, max_size=4)) if draw(st.integers(0, 4)) else None
    held = None
    if documents is not None:
        held = text_of([votes(documents)] + draw(starting)[1:], documents)
    papers = list(documents or [])
    tried = [votes(papers)] + draw(starting)[1:]
    for damage in draw(st.lists(st.integers(0, 5), max_size=2)):
        if damage == 0:
            tried[0] = draw(number)
        elif damage == 1:
            papers = draw(st.lists(document, max_size=4))
            tried[0] = votes(papers) if draw(st.booleans()) else tried[0]
        elif damage == 2 and papers:
            papers.pop(draw(st.integers(0, len(papers) - 1)))
            tried[0] = votes(papers) if draw(st.booleans()) else tried[0]
    new = text_of(tried, papers)
    for _ in range(draw(st.sampled_from([0, 0, 1, 2]))):
        place = draw(st.integers(0, len(new)))
        mark = draw(st.sampled_from(["", "\n", "\r\n", "=", "==", " ", "-", "A", "/", "\0"]))
        cut = draw(st.integers(0, 2))
        new = new[:place] + mark + new[place + cut :]
    return held, new


@pytest.fixture(scope="module")
def d():
    return Dapp(AlgorandClient.from_environment())


@settings(max_examples=1500, **SETTINGS)
@given(attempts())
def test_the_writer_can_do_what_the_rule_says_and_no_more(d, attempt):
    """In one group: the creator's box, votes_of, the writer's text, votes_of again."""
    held, new = attempt
    name = decode_address(d.stranger.address)
    read = (VOTES_OF, name)
    calls = [
        (d.stranger, *read),
        (d.writer, WRITE, arg(name), arg(new.encode())),
        (d.stranger, *read),
    ]
    if held:
        calls.insert(0, (d.creator, WRITE, arg(name), arg(held.encode())))
    group = d.simulate(
        *(d.txn(account.address, *args, names=[name]) for account, *args in calls)
    )
    accepted = "failure-message" not in group
    event("accepted" if accepted else "refused")
    assert accepted == allowed(held, new), group.get("failure-message")
    if not accepted:
        assert group["failed-at"] == [len(calls) - 2], "refused, but not to the writer"
    else:
        first, last = (
            int.from_bytes(base64.b64decode(result["txn-result"]["logs"][0])[4:], "big")
            for result in (group["txn-results"][-3], group["txn-results"][-1])
        )
        values = deserialize_values_data(new)
        assert first == last == values[0], "contract and scripts read the same votes"
        assert serialize_values(values) == new, "and nothing hides in the text"


@settings(max_examples=1000, **SETTINGS)
@given(attempts())
def test_the_creator_can_write_every_well_formed_text_and_no_other(d, attempt):
    _, new = attempt
    name = decode_address(d.stranger.address)
    group = d.simulate(
        d.txn(d.creator.address, WRITE, arg(name), arg(new.encode()), names=[name]),
        d.txn(d.stranger.address, VOTES_OF, name, names=[name]),
    )
    accepted = "failure-message" not in group
    event("accepted" if accepted else "refused")
    assert accepted == well_formed(new), group.get("failure-message")


@settings(max_examples=300, **SETTINGS)
@given(starting, st.lists(document, max_size=15))
def test_up_to_15_documents_survive_the_scripts(values, documents):
    """Reading, recomputing and writing again changes nothing but the two sums."""
    held = text_of(values, documents)
    read = deserialize_values_data(held)
    assert read[:6] == values
    assert list(zip(read[6::2], read[7::2])) == documents
    votes, permission = calculate_votes_and_permission(read)
    total = sum(amount for amount, _ in documents)
    assert votes == total // 10**6
    assert permission == total + values[3] + values[5]
