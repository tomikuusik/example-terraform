"""Write decoded data as the `default` of a platform variable (modules/defaults/variables.tf), formatted as `tofu fmt` does."""

import json
import re
from typing import Any

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")


def string(s: str) -> str:
    """A quoted HCL string; ${ and %{ escaped, so the value stays literal."""
    return json.dumps(s, ensure_ascii=False).replace("${", "$${").replace("%{", "%%{")


def key(k: str) -> str:
    return k if IDENT.match(k) else string(k)


def scalar(v: Any) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return json.dumps(v)
    return string(str(v))


def inline(v: Any) -> str | None:
    """v on one line - scalars, lists of scalars, flat objects - else None."""
    if isinstance(v, dict):
        parts = [inline(x) for x in v.values()]
        if not v:
            return "{}"
        if any(p is None or isinstance(x, (dict, list)) for p, x in zip(parts, v.values())):
            return None
        return "{ " + ", ".join(f"{key(k)} = {p}" for k, p in zip(v, parts)) + " }"
    if isinstance(v, list):
        if any(isinstance(x, (dict, list)) for x in v):
            return None
        return "[" + ", ".join(scalar(x) for x in v) + "]"
    return scalar(v)


def block(v: Any, depth: int) -> str:
    """v at nesting depth (2 spaces each); objects multi-line with aligned `=`."""
    pad = "  " * depth
    if isinstance(v, list):
        lines = [f"{pad}  {inline(x) if inline(x) is not None else block(x, depth + 1).lstrip()}," for x in v]
        return "[\n" + "\n".join(lines) + f"\n{pad}]"
    if not isinstance(v, dict) or not v:
        return inline(v) or "{}"
    rendered = [(key(k), inline(x) if not isinstance(x, dict) or not x else None, x) for k, x in v.items()]
    # tofu fmt aligns `=` over a run of one-line attributes; a multi-line one ends the run, unaligned.
    out: list[str] = []
    run: list[tuple[str, str]] = []

    def flush() -> None:
        width = max((len(rk) for rk, _ in run), default=0)
        out.extend(f"{pad}  {rk.ljust(width)} = {rv}" for rk, rv in run)
        run.clear()

    for k, one, x in rendered:
        if one is not None:
            run.append((k, one))
        else:
            flush()
            out.append(f"{pad}  {k} = {block(x, depth + 1)}")
    flush()
    return "{\n" + "\n".join(out) + f"\n{pad}}}"


def dump_default(text: str, name: str, value: Any) -> str:
    """text with value as the default of `variable "<name>"`, whose last attribute `default` must be."""
    found = re.search(rf'^variable "{name}" {{\n', text, re.M)
    if found is None:
        raise ValueError(f"no variable {name!r}")
    start = found.start()
    end = text.index("\n}\n", start)  # the block's closing brace: the only `}` at column 0
    i = text.rindex("\n  default = ", start, end)
    return f"{text[: i + 1]}  default = {block(value, 1)}{text[end:]}"
