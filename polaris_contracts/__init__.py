"""polaris-contracts — the typed inter-layer interface for the Polaris stack.

Substrate → Research → Discovery → Strategy. JSON Schema is the single source of
truth (this package ships the canonical schemas as package data); Python and TS
clients are generated from it. Deterministic services EMIT contract artifacts
(with content hashes); cold-path LLM agents narrate/opine over a FIXED artifact
and may never change facts or rankings.

ADR: Decisions/2026-06-26-multi-repo-shared-contracts-package (EPIC-60 / MPM-664).

Usage (any layer, emitter or consumer):
    from polaris_contracts import schema, validate, SCHEMA_NAMES
    validate(my_bundle, "evidence_bundle")   # raises jsonschema.ValidationError
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

import jsonschema

__all__ = ["SCHEMA_NAMES", "schemas_dir", "schema", "schemas", "validate"]

SCHEMA_NAMES = (
    "evidence_bundle",
    "discovery_candidate",
    "research_answer",
    "strategy_candidate",
    "lens_descriptor",
    "lens_request",
)

_HERE = os.path.dirname(os.path.abspath(__file__))


def schemas_dir() -> str:
    """Absolute path to the packaged canonical JSON Schemas."""
    return os.path.join(_HERE, "schemas")


@lru_cache(maxsize=None)
def schema(name: str) -> dict:
    """Return the parsed JSON Schema for a contract by name."""
    if name not in SCHEMA_NAMES:
        raise KeyError(f"unknown contract {name!r}; known: {SCHEMA_NAMES}")
    with open(os.path.join(schemas_dir(), f"{name}.schema.json")) as fh:
        return json.load(fh)


def schemas() -> dict[str, dict]:
    """All contract schemas keyed by name."""
    return {name: schema(name) for name in SCHEMA_NAMES}


def validate(artifact: dict, name: str) -> None:
    """Validate one artifact against a named contract. Raises on violation."""
    jsonschema.validate(artifact, schema(name))
