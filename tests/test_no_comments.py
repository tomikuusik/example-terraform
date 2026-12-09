"""No comment in any tracked file outside the Markdown docs: the explanation lives in the docs (README.md#checks).
The one exception: environments/<env>/unmanaged_rules.tf, the owner's hand-edited rules with commented presets."""

import io
import re
import tokenize
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from tests.test_layout import REPO, tracked

HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_]\w*)\1")
TOFU_LOCK_HEADER = '# This file is maintained automatically by "tofu init".\n# Manual edits may be lost in future updates.\n'


def shell(text: str) -> list[int]:
    """Lines with a `#` that starts a word outside quotes and heredoc bodies: bash, the Dockerfile, .env files."""
    found: list[int] = []
    quote = ""
    pending: list[str] = []
    end = ""
    for n, line in enumerate(text.splitlines(), 1):
        if end:
            end = "" if line.strip() == end else end
            if not end and pending:
                end = pending.pop(0)
            continue
        j = 0
        while j < len(line):
            c = line[j]
            if quote == "'":
                quote = "" if c == "'" else quote
            elif quote == '"':
                j += c == "\\"
                quote = "" if c == '"' else quote
            elif c == "\\":
                j += 1
            elif c in "'\"":
                quote = c
            elif c == "#" and (j == 0 or line[j - 1] in " \t;&|("):
                found.append(n)
                break
            elif (m := HEREDOC.match(line, j)) and not line.startswith("<<<", j):
                pending.append(m[2])
                j = m.end() - 1
            j += 1
        if pending and not quote:
            end = pending.pop(0)
    return found


def hcl(text: str) -> list[int]:
    """Lines with a `#`, `//` or `/* */` comment outside strings, their `${…}` and heredocs."""
    found: set[int] = set()
    modes = ["code"]
    n, i, end = 1, 0, ""
    while i < len(text):
        c = text[i]
        if c == "\n":
            n += 1
            if end:
                stop = text.find("\n", i + 1)
                while stop != -1 and text[i + 1:stop].strip() != end:
                    n, i = n + 1, stop
                    stop = text.find("\n", i + 1)
                end = ""
        elif modes[-1] == "str":
            if c == "\\":
                i += 1
            elif c == '"':
                modes.pop()
            elif text.startswith(("${", "%{"), i):
                modes.append("code")
                i += 1
        elif c == '"':
            modes.append("str")
        elif c == "{":
            modes.append("code")
        elif c == "}" and len(modes) > 1:
            modes.pop()
        elif c == "#" or text.startswith("//", i):
            found.add(n)
            i = text.find("\n", i) - 1 if "\n" in text[i:] else len(text)
        elif text.startswith("/*", i):
            close = text.find("*/", i)
            found.update(range(n, n + text.count("\n", i, close) + 1))
            n += text.count("\n", i, close)
            i = close + 1
        elif m := re.compile(r"<<-?([A-Za-z_]\w*)").match(text, i):
            end = m[1]
            i = m.end() - 1
        i += 1
    return sorted(found)


def toml(text: str) -> list[int]:
    """Lines with a `#` outside TOML's four kinds of string."""
    found: set[int] = set()
    n, i, quote = 1, 0, ""
    while i < len(text):
        c = text[i]
        if c == "\n":
            n += 1
        elif quote:
            if quote[0] == '"' and c == "\\":
                i += 1
            elif text.startswith(quote, i):
                i += len(quote) - 1
                quote = ""
        elif c in "\"'":
            quote = c * 3 if text.startswith(c * 3, i) else c
            i += len(quote) - 1
        elif c == "#":
            found.add(n)
            i = text.find("\n", i) - 1 if "\n" in text[i:] else len(text)
        i += 1
    return sorted(found)


def python(text: str) -> list[int]:
    """Lines with a `#` comment token: docstrings and strings are not comments."""
    tokens = tokenize.generate_tokens(io.StringIO(text).readline)
    return [t.start[0] for t in tokens if t.type == tokenize.COMMENT]


def yaml_(text: str) -> list[int]:
    """Lines with a `#` outside every YAML scalar, and comments in the bash of `run:` and `entry:` values."""
    found: list[int] = []
    scalars: list[tuple[int, int]] = []
    key = ""
    for t in yaml.scan(text):
        if isinstance(t, yaml.ScalarToken):
            scalars.append((t.start_mark.index, t.end_mark.index))
            if key in ("run", "entry"):
                first = t.start_mark.line + (2 if t.style in ("|", ">") else 1)
                found += [first + k - 1 for k in shell(t.value)]
            key = t.value if t.plain else ""
        elif not isinstance(t, yaml.ValueToken):
            key = ""
    for i in (m.start() for m in re.finditer("#", text)):
        if not any(a <= i < b for a, b in scalars):
            found.append(text.count("\n", 0, i) + 1)
    return sorted(set(found))


def lock(text: str) -> list[int]:
    """A .terraform.lock.hcl: the header `tofu init` writes is allowed, the only comment a format requires."""
    return hcl(text.replace(TOFU_LOCK_HEADER, "\n\n", 1) if text.startswith(TOFU_LOCK_HEADER) else text)


def lines(text: str) -> list[int]:
    """Lines that start with `#`: .gitignore, .dockerignore, .gitattributes, .shellcheckrc."""
    return [n for n, line in enumerate(text.splitlines(), 1) if line.lstrip().startswith("#")]


def none(text: str) -> list[int]:
    return []


def xml(text: str) -> list[int]:
    return [text.count("\n", 0, m.start()) + 1 for m in re.finditer("<!--", text)]


def scanner(path: str, text: str) -> Callable[[str], list[int]] | None:
    name = Path(path).name
    by_suffix: list[tuple[tuple[str, ...], Callable[[str], list[int]]]] = [
        ((".md",), none),
        ((".py",), python),
        ((".terraform.lock.hcl",), lock),
        ((".tf", ".hcl"), hcl),
        ((".yml", ".yaml"), yaml_),
        ((".toml", ".lock", ".toml.example"), toml),
        ((".json",), none),
        ((".svg",), xml),
        ((".gitignore", ".dockerignore", ".gitattributes", ".shellcheckrc"), lines),
        ((".sh", ".env.example"), shell),
    ]
    for suffixes, scan in by_suffix:
        if name.endswith(suffixes):
            return scan
    if name == ".gitkeep" and not text:
        return none
    if name == "Dockerfile" or re.match(r"#!/usr/bin/env (ba)?sh\n", text):
        return shell
    return None


def comments(path: str, text: str) -> list[int]:
    if Path(path).name == "unmanaged_rules.tf":
        return []
    scan = scanner(path, text)
    assert scan, f"{path}: no comment syntax known for this file: add it to scanner()"
    return [n for n in scan(text) if not (n == 1 and text.startswith("#!"))]


def test_no_tracked_file_outside_the_docs_has_a_comment() -> None:
    found = [f"{f}:{n}" for f in tracked() if (REPO / f).is_file() for n in comments(f, (REPO / f).read_text())]
    assert not found, "comments (the explanation goes to the docs, a tool directive to its config file):\n" + "\n".join(found)


@pytest.mark.parametrize(
    ("path", "text", "lines_"),
    [
        ("bin/x", "#!/usr/bin/env bash\n# why\necho $# ${#a[@]} ${x#p} 'a # b' \"c # d\" # e\n", [2, 3]),
        ("bin/x", "#!/usr/bin/env bash\ncat <<'EOF'\n# data\nEOF\njq '.a # b\n  | .c' x\necho ok\n", []),
        ("Dockerfile", "# syntax=docker/dockerfile:1\nFROM x\nRUN a \\\n # b\n && c # d\n", [1, 4, 5]),
        ("m.tf", 'a = "${b} # // /* c"\nd = 1 # e\n// f\n/* g\nh */\ni = <<EOT\n# j\nEOT\nk = "http://x"\n', [2, 3, 4, 5]),
        ("m.py", "#!/usr/bin/env python\n'''# doc'''\nx = '# s'  # c\n# d\n", [3, 4]),
        ("p.toml", 'a = "# s" # c\nb = """\n# t\n"""\n# d\n', [1, 5]),
        ("w.yml", "on: push # c\njobs:\n  a:\n    steps:\n      - run: |\n          echo \"$#\"\n          # c\n        name: '# n'\n", [1, 7]),
        (".gitignore", "# c\n*.log\n", [1]),
        (".terraform.lock.hcl", TOFU_LOCK_HEADER + "# c\nprovider \"x\" {}\n", [3]),
        ("environments/test/unmanaged_rules.tf", "# c\nlocals {}\n", []),
        ("environments/test/other.tf", "# c\nlocals {}\n", [1]),
    ],
)
def test_a_comment_is_found_and_data_is_not(path: str, text: str, lines_: list[int]) -> None:
    assert comments(path, text) == lines_
