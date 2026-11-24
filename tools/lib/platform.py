"""Read the platform data: the `default` of a data variable in PLATFORM_FILE, literal values only."""

import re
from pathlib import Path
from typing import Any

import hcl2

OPTIONS = hcl2.SerializationOptions(strip_string_quotes=True, explicit_blocks=False, with_comments=False)
# The file holding the platform data variables (relative to the repository root), and their names.
PLATFORM_FILE = "modules/defaults/variables.tf"
DATA = ("conventions", "instance", "alm")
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


def load_default(path: Path, name: str) -> Any:
    """The `default` of `variable "<name>"` in path (PLATFORM_FILE)."""
    with Path(path).open() as f:
        data = hcl2.load(f, serialization_options=OPTIONS)
    for block in data.get("variable", []):
        if name in block and "default" in block[name]:
            return literal(block[name]["default"], f"{path}: var.{name} default")
    raise ValueError(f"{path}: no default for var.{name}")
