"""Read the platform data (platform/*.tf): one `locals` value per file, literal values only."""

import re
from pathlib import Path
from typing import Any

import hcl2

OPTIONS = hcl2.SerializationOptions(strip_string_quotes=True, explicit_blocks=False, with_comments=False)
TEMPLATE = re.compile(r"(?<![$%])[$%]\{")  # ${...} / %{...}; $${ and %%{ are escapes for the literal text


def literal(value: Any, where: str) -> Any:
    """value with HCL template escapes undone; ValueError for an expression (only literals are data)."""
    if isinstance(value, str):
        if TEMPLATE.search(value):
            raise ValueError(f"{where}: {value!r} is an expression - platform data must be literal values")
        return value.replace("$${", "${").replace("%%{", "%{")
    if isinstance(value, dict):
        return {literal(k, where): literal(v, f"{where}.{k}") for k, v in value.items()}
    if isinstance(value, list):
        return [literal(v, where) for v in value]
    return value


def load_local(path: Path, name: str) -> Any:
    """The value of `locals { <name> = ... }` in path."""
    with Path(path).open() as f:
        data = hcl2.load(f, serialization_options=OPTIONS)
    for block in data.get("locals", []):
        if name in block:
            return literal(block[name], f"{path}: local.{name}")
    raise ValueError(f"{path}: no local.{name}")
