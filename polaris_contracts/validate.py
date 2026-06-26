"""Validate contract artifacts against the canonical schemas. Exit 0 = conform.

Pure: depends only on the schemas + jsonschema — NO import of any layer's emit
code. The emit<->schema drift guard (which runs producer code live) lives with
each emitter (e.g. the argus graph test suite), not here.

  polaris-contracts-validate                 # validate the bundled golden fixtures
  polaris-contracts-validate a.json b.json   # validate specific artifact files

A discovery_candidate fixture may be a JSON array (each item validated).
Schema is chosen by filename prefix (evidence_bundle*.json -> evidence_bundle).
"""
from __future__ import annotations

import glob
import json
import os
import sys

import jsonschema

from . import SCHEMA_NAMES, schema

_HERE = os.path.dirname(os.path.abspath(__file__))
_FIXTURES = os.path.normpath(os.path.join(_HERE, os.pardir, "fixtures"))


def _schema_for(path: str) -> str | None:
    base = os.path.basename(path)
    for name in SCHEMA_NAMES:
        if base.startswith(name):
            return name
    return None


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    paths = argv or sorted(glob.glob(os.path.join(_FIXTURES, "*.json")))
    fails = 0
    checked = 0
    for path in paths:
        name = _schema_for(path)
        if not name:
            print(f"  ? {os.path.basename(path)}: no schema match (skip)")
            continue
        with open(path) as fh:
            data = json.load(fh)
        items = data if isinstance(data, list) else [data]
        item_fail = 0
        for i, item in enumerate(items):
            checked += 1
            try:
                jsonschema.validate(item, schema(name))
            except jsonschema.ValidationError as exc:
                fails += 1
                item_fail += 1
                where = "/".join(map(str, exc.path))
                print(f"  ✗ {os.path.basename(path)}[{i}] ({name}): {exc.message} @ {where}")
        if not item_fail:
            print(f"  ✓ {os.path.basename(path)} ({name}, {len(items)} item(s))")
    print(f"\n{checked} item(s) checked, {fails} violation(s) — {'PASS' if not fails else 'FAIL'}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
