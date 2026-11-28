#!/usr/bin/env python3
"""Checks the architecture hub's contracts against compat/matrix.toml.

Run from anywhere:  python3 scripts/check_contracts.py
Exit 0 = all good, 1 = at least one error (printed one per line).

What it checks
- every contract path in the matrix exists, parses as JSON and matches its sha256
  (a contract with empty sha256 is "not written yet": reported as a note, not an error)
- every component only names contracts that the matrix defines
- a vendored copy's pinned sha256 equals the contract's sha256 (drift between repos)
- every *.json under contracts/ parses
Stdlib only (Python 3.11+ for tomllib), so CI needs no installs.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX = ROOT / "compat" / "matrix.toml"


def sha256(path: Path) -> str:
    # Hash raw bytes: consumers compare the exact file they vendor
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    notes: list[str] = []
    matrix = tomllib.loads(MATRIX.read_text(encoding="utf-8"))
    contracts: dict = matrix.get("contracts", {})

    # 1. Contracts: present, valid JSON, hash matches
    for name, c in contracts.items():
        path = ROOT / c["path"]
        want = c.get("sha256", "")
        if not want:
            notes.append(f"note: contract {name} not written yet ({c['path']})")
            continue
        if not path.is_file():
            errors.append(f"contract {name}: missing file {c['path']}")
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"contract {name}: invalid JSON: {e}")
        got = sha256(path)
        if got != want:
            errors.append(f"contract {name}: sha256 {got} != matrix {want}")

    # 2. Components: known contracts, vendored pins equal to the canonical hash
    for comp, spec in matrix.get("components", {}).items():
        for use in spec.get("uses", []):
            cname = use.get("contract")
            if cname not in contracts:
                errors.append(f"component {comp}: unknown contract {cname}")
                continue
            pin = use.get("sha256")
            canon = contracts[cname].get("sha256")
            if pin and canon and pin != canon:
                errors.append(f"component {comp}: vendored {cname} pin {pin[:12]} != canonical {canon[:12]} (drift)")

    # 3. Every JSON file under contracts/ must parse, even if not in the matrix yet
    for p in sorted((ROOT / "contracts").rglob("*.json")):
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{p.relative_to(ROOT)}: invalid JSON: {e}")

    for line in notes + errors:
        print(line)
    print(f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
