"""HCL: read literal values (python-hcl2; template escapes undone, expressions refused) and the module blocks of a
folder; write strings, values and blocks in `tofu fmt` form (one writer for the generator and the tools)."""

import json
import re
from pathlib import Path
from typing import Any

import hcl2

Json = dict[str, Any]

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


def modules(folder: Path) -> dict[str, Json]:
    """Module name => its attributes (python-hcl2 values, literals unquoted) for every module block in folder/*.tf."""
    out: dict[str, Json] = {}
    for f in sorted(folder.glob("*.tf")):
        with f.open() as fh:
            for block in hcl2.load(fh, serialization_options=OPTIONS).get("module", []):
                out.update(block)
    return out


def string(s: str) -> str:
    """A quoted HCL string; ${ and %{ escaped, so the value stays literal."""
    return json.dumps(s, ensure_ascii=False).replace("${", "$${").replace("%{", "%%{")


KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")


def key(k: str) -> str:
    """An object key: bare when an identifier (not null, true, false), else quoted."""
    return k if KEY.match(k) and k not in ("null", "true", "false") else string(k)


class Ref(str):
    """An expression written as is: a reference such as var.gates.strict.name."""


def ident(s: str) -> str:
    """A name usable as a block label and attribute: [a-z0-9_], not starting with a digit."""
    out = re.sub(r"[^a-z0-9_]", "_", s.lower()) or "_"
    return "_" + out if out[0].isdigit() else out


def value(v: Any, indent: int = 0) -> str:
    """v as an HCL expression; maps and lists of maps over several lines."""
    if isinstance(v, Ref):
        return str(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    if isinstance(v, (int, float)):
        return json.dumps(v)
    if isinstance(v, str):
        return string(v)
    if isinstance(v, dict):
        if not v:
            return "{}"
        return "{\n" + body([(k if isinstance(k, Ref) else key(k), x) for k, x in v.items()], indent + 1) + "  " * indent + "}"
    if isinstance(v, list):
        if not any(isinstance(x, (dict, list)) for x in v):
            return "[" + ", ".join(value(x) for x in v) + "]"
        pad = "  " * (indent + 1)
        return "[\n" + "".join(f"{pad}{value(x, indent + 1)},\n" for x in v) + "  " * indent + "]"
    raise TypeError(f"no HCL for {type(v).__name__}")


def body(attrs: list[tuple[str, Any]], indent: int) -> str:
    """Attribute lines; `=` aligned in each run of one-line attributes, as tofu fmt does."""
    pad = "  " * indent
    out: list[str] = []
    run: list[tuple[str, str]] = []

    def flush() -> None:
        width = max((len(k) for k, _ in run), default=0)
        out.extend(f"{pad}{k.ljust(width)} = {x}\n" for k, x in run)
        run.clear()

    for k, v in attrs:
        x = value(v, indent)
        if "\n" in x:
            flush()
            out.append(f"{pad}{k} = {x}\n")
        else:
            run.append((k, x))
    flush()
    return "".join(out)


def block(kind: str, labels: list[str], attrs: list[tuple[str, Any]]) -> str:
    """kind "label" … { attrs }; attributes whose value is None are left out."""
    head = " ".join([kind, *(string(x) for x in labels)])
    return head + " {\n" + body([(k, v) for k, v in attrs if v is not None], 1) + "}\n"
