"""Pure interface tests: the schemas are valid JSON Schema and the golden
fixtures conform. The live emit<->schema drift guard (which runs producer code)
lives with each emitter, not here. Run: python -m pytest tests/ -q"""
import glob
import json
import os

import jsonschema
import pytest

from polaris_contracts import SCHEMA_NAMES, schema, validate
from polaris_contracts.validate import _schema_for

_FIXTURES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures")


def test_schemas_are_valid_jsonschema():
    for name in SCHEMA_NAMES:
        jsonschema.Draft202012Validator.check_schema(schema(name))


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(_FIXTURES, "*.json"))))
def test_fixture_conforms(path):
    name = _schema_for(path)
    assert name, f"no schema matches fixture {os.path.basename(path)}"
    with open(path) as fh:
        data = json.load(fh)
    for item in (data if isinstance(data, list) else [data]):
        validate(item, name)
