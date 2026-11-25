"""Read literal values from HCL (python-hcl2): template escapes undone, expressions refused."""

import re
from typing import Any

import hcl2

OPTIONS = hcl2.SerializationOptions(strip_string_quotes=True, explicit_blocks=False, with_comments=False)
TEMPLATE = re.compile(r"(?<![$%])[$%]\{")


def literal(value: Any, where: str) -> Any:
    """value with HCL template escapes undone; ValueError for an expression (only literals are data)."""
    if isinstance(value, str):
        if TEMPLATE.search(value):
            raise ValueError(f"{where}: {value!r} is an expression - only literal values are data")
        return value.replace("$${", "${").replace("%%{", "%{")
    if isinstance(value, dict):
        return {literal(k, where): literal(v, f"{where}.{k}") for k, v in value.items()}
    if isinstance(value, list):
        return [literal(v, where) for v in value]
    return value
