#!/usr/bin/env python3
"""Break the contract one rule at a time. Who notices: the project's unit tests, or the attacks?

    PERMISSION_DAPP=/path/to/permission-dapp python3 mutate.py

Works on a copy in a temporary folder. The second column needs puyapy and ./node.sh start.
A rule that no unit test protects can be lost in a later change without anybody seeing it.
"""

import ast
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(
    os.environ.get("PERMISSION_DAPP", HERE / "../../frontend/website/permissiondapp")
).resolve()
SWAPS = [  # (exact text, replacement): each must occur once
    ("        if not is_creator:\n", "        if is_creator:\n"),
    ("        self._check_value(actual_value)\n        if not is_creator:\n", "        if not is_creator:\n            self._check_value(actual_value)\n"),
    ("raw.length >= STARTING_BYTES", "raw.length > STARTING_BYTES"),
    ("raw.length >= STARTING_BYTES", "raw.length + DOCUMENT_BYTES >= STARTING_BYTES"),
    ("raw.length * 4 == value.length * 3", "raw.length * 4 <= value.length * 3"),
    (") % DOCUMENT_BYTES == 0", ") % 3 == 0"),
    ("        position = UInt64(STARTING_BYTES)\n", "        position = UInt64(STARTING_BYTES + DOCUMENT_BYTES)\n"),
    ("            position += DOCUMENT_BYTES\n", "            position += DOCUMENT_BYTES * 2\n"),
    ("            total += op", "            total = op"),
    ("total // MICRO", "(total + MICRO // 2) // MICRO"),
    ("op.extract_uint64(raw, 0) == total", "op.extract_uint64(raw, 0) <= total"),
    ("op.extract_uint64(raw, 0) == total", "op.extract_uint64(raw, 0) >= total"),
    ("op.extract_uint64(raw, 0) == total // MICRO", "op.extract_uint32(raw, 4) == total // MICRO"),
    ("        votes = UInt64(0)\n", "        votes = self._votes(value)\n"),
    (
        "        documents = Bytes()\n",
        "        documents = op.substring(value, STARTING_CHARACTERS, value.length)\n",
    ),
    ("self._votes(value) == votes", "self._votes(value) <= votes"),
    ("self._votes(value) == votes", "self._votes(value) % 2**56 == votes % 2**56"),
    ("== documents\n", "!= documents\n"),
    ("op.substring(value, STARTING_CHARACTERS, value.length) == documents", "value.length == STARTING_CHARACTERS + documents.length"),
    ("documents = op.substring(current, STARTING_CHARACTERS, current.length)", "documents = op.substring(current, 0, 0)"),
    ("            op.Box.delete(actual_box_name)\n", "            pass\n"),
    ("            return arc4.UInt64(0)\n", "            return arc4.UInt64(1)\n"),
    ("return op.extract_uint64(raw, 0)", "return op.extract_uint64(raw, 1)"),
]


def mutants(source):
    rows = source.splitlines(keepends=True)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assert):
            changed = rows.copy()
            changed[node.lineno - 1 : node.end_lineno] = [" " * node.col_offset + "pass\n"]
            yield f"drop: {ast.unparse(node.msg)}  (line {node.lineno})", "".join(changed)
    for old, new in SWAPS:
        if source.count(old) != 1:
            print(f"  STALE {old!r} occurs {source.count(old)} times")
            continue
        yield f"swap: {old.strip()} -> {new.strip()}", source.replace(old, new)


def run(command, **kwargs):
    env = {k: v for k, v in os.environ.items() if k != "DJANGO_SETTINGS_MODULE"}
    env.update(PYTHONDONTWRITEBYTECODE="1", **kwargs.pop("env", {}))
    return subprocess.run(command, env=env, capture_output=True, text=True, **kwargs)


def unit_tests(folder):
    options = "-p no:django -p no:cacheprovider -c /dev/null --noconftest -x -q".split()
    return run(
        [sys.executable, "-m", "pytest", *options, "tests/test_contract.py"],
        cwd=folder / "dapp",
        env={"PYTHONPATH": str(folder / "dapp")},
    )


def attacks(folder):
    built = run(["puyapy", "contract.py", "--out-dir", "artifacts"], cwd=folder / "dapp")
    if built.returncode:
        return built
    return run(
        [str(HERE / "run-attacks.sh"), "attacks.py", "properties.py", "-x", "-q"],
        env={"PERMISSION_DAPP": str(folder)},
    )


def node_answers():
    try:
        return urllib.request.urlopen("http://localhost:4111/health", timeout=3).status == 200
    except OSError:
        return False


with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary)
    skip = shutil.ignore_patterns(".env", "__pycache__", "DAO")
    shutil.copytree(ROOT / "dapp", folder / "dapp", ignore=skip)
    target = folder / "dapp/contract.py"
    original = target.read_text()
    checks = [unit_tests] + ([attacks] if shutil.which("puyapy") and node_answers() else [])
    if any(check(folder).returncode for check in checks):
        sys.exit("a check fails before any change")
    missed = dict.fromkeys(checks, 0)
    total = 0
    print(f"  {'unit tests':10} {'attacks':10} change")
    for name, text in mutants(original):
        target.write_text(text)
        total += 1
        results = []
        for check in checks:
            survived = check(folder).returncode == 0
            missed[check] += survived
            results.append("MISSED" if survived else "caught")
        print(f"  {results[0]:10} {(results + ['not run'])[1]:10} {name}", flush=True)
    for check in checks:
        print(f"{check.__name__}: {total - missed[check]} of {total} caught")
