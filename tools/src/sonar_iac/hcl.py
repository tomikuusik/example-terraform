"""HCL: read literal values (python-hcl2; template escapes undone, expressions refused) and the module blocks of a
folder; decode a block's attributes for editing (references kept, the generator's merge / concat with local.team
taken apart) and write strings, values and blocks in `tofu fmt` form (one writer for the generator and the tools)."""

import json
import re
from pathlib import Path
from typing import Any, NamedTuple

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


def locals_value(path: Path, name: str) -> Any:
    """The literal value of local `name` in the file; None when the file or the local is missing."""
    if not path.exists():
        return None
    with path.open() as f:
        found = [v[name] for v in hcl2.load(f, serialization_options=OPTIONS).get("locals", []) if name in v]
    return literal(found[-1], f"{path}: {name}") if found else None


EXPR = re.compile(r"\$\{(.*)\}", re.S)
COMPOSED = re.compile(r"(merge|concat)\(local\.team\.(\w+), (.*)\)", re.S)


class Team(NamedTuple):
    """A team value with the project's own over it: merge(local.team.<field>, {own}) or concat(local.team.<field>, [own])."""
    fn: str
    field: str
    own: Any


def parse(expr: str) -> Any:
    """An HCL expression's python-hcl2 value."""
    return hcl2.loads(f"v = {expr}\n", serialization_options=OPTIONS)["v"]


def decode(value: Any, where: str) -> Any:
    """A python-hcl2 attribute value for editing: literals unescaped, an expression a Ref (a Team for the generator's
    merge / concat with local.team). ValueError for a string template, which has no form here."""
    if isinstance(value, str) and (m := EXPR.fullmatch(value)) and not value.startswith("$${"):
        if "${" in m[1]:
            raise ValueError(f"{where}: {value!r} is a string template - edit it by hand")
        if c := COMPOSED.fullmatch(m[1]):
            return Team(c[1], c[2], decode(parse(c[3]), where))
        return Ref(m[1])
    if isinstance(value, dict):
        return {literal(k, where): decode(v, f"{where}.{k}") for k, v in value.items()}
    if isinstance(value, list):
        return [decode(v, where) for v in value]
    return literal(value, where)


def encode(value: Any) -> Any:
    """decode's result as writer values."""
    if isinstance(value, Team):
        return Ref(f"{value.fn}(local.team.{value.field}, {inline(encode(value.own))})")
    if isinstance(value, dict):
        return {k: encode(v) for k, v in value.items()}
    if isinstance(value, list):
        return [encode(v) for v in value]
    return value


def inline(v: Any) -> str:
    """A one-line map or list (inside merge / concat)."""
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{key(k)} = {inline(x)}" for k, x in v.items()) + " }"
    if isinstance(v, list):
        return "[" + ", ".join(inline(x) for x in v) + "]"
    return value(v)


def blocks(path: Path, kind: str) -> list[tuple[str, Json]]:
    """(label, attributes) of every `kind` block in the file (python-hcl2 values)."""
    with path.open() as f:
        return [(label, attrs) for b in hcl2.load(f, serialization_options=OPTIONS).get(kind, []) for label, attrs in b.items()]


def string(s: str) -> str:
    """A quoted HCL string; ${ and %{ escaped, so the value stays literal."""
    return json.dumps(s, ensure_ascii=False).replace("${", "$${").replace("%{", "%%{")


KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")


def key(k: str) -> str:
    """An object key: bare when an identifier (not null, true, false), else quoted."""
    return k if KEY.fullmatch(k) and k not in ("null", "true", "false") else string(k)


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
