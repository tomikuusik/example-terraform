"""What a generation run produces besides the platform data: the model (every object's data, by path) and the report
(what the data files cannot express, by section)."""

import re
from urllib.parse import urlsplit

from sonar_iac.common import Json


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"


def webhook(w: Json) -> str:
    """Report line: the host only - a webhook URL may carry credentials or tokens."""
    return f"webhook '{w['name']}' -> {urlsplit(w.get('url', '')).hostname or '?'}" + (" (has a secret)" if w.get("hasSecret") else "")


class Model:
    """Path => data of every object: data/quality_gates/<slug>.yaml, data/projects/<team>/<KEY>.yaml, _team.yml ...
    The paths are names, not files: hcl.py renders the model as .tf files, imports.py computes the addresses from it."""

    def __init__(self) -> None:
        self.files: dict[str, Json] = {}

    def emit(self, path: str, data: Json) -> None:
        self.files[path] = data

    def free(self, base: str, sep: str) -> str:
        """base, else base<sep>2, base<sep>3 ... - the first path not emitted yet."""
        path, n = f"{base}.yaml", 1
        while path in self.files:
            n += 1
            path = f"{base}{sep}{n}.yaml"
        return path


class Report:
    def __init__(self) -> None:
        self.sections: dict[str, list[str]] = {}
        # the provider splits association IDs on "/": a gate / profile named with one cannot be associated
        self.needs_rename: dict[tuple[str, str, str], list[str]] = {}  # (kind, name, language) => project keys

    def note(self, section: str, line: str) -> None:
        self.sections.setdefault(section, []).append(line)
