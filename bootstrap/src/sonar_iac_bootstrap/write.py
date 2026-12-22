"""What the bootstrap writes: collected while it reads, written in one go at the end."""

import json
import re
import shutil
from collections import Counter
from functools import cached_property
from pathlib import Path
from typing import Any

TEAM = re.compile(r"^[a-z][a-z0-9-]*$")
RESERVED = {"generated", "for"}
EXAMPLES = 3


def dump(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def load(path: Path) -> Any:
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as error:
        raise SystemExit(f"nothing written: {path}: {error}") from None


def slug(key: str) -> str:
    """A file name for a project key: lower case, so two keys never differ by case only on a file system that ignores
    it, and at most 200 characters, so a 400-character key still fits."""
    return re.sub(r"[^a-z0-9._-]", "_", key.lower())[:200]


def check_team(team: str) -> str:
    if not TEAM.match(team) or team in RESERVED:
        raise SystemExit(f"team {team!r}: a team name matches ^[a-z][a-z0-9-]*$ and is not one of {', '.join(sorted(RESERVED))}")
    return team


def teams_tf(teams: list[str]) -> str:
    if not teams:
        return "locals {\n  teams = {}\n}\n"
    label = {t: t.replace("-", "_") for t in teams}  # snake_case, as TFLint wants it
    modules = "".join(f'module "{label[t]}" {{\n  source = "./{t}/data"\n}}\n\n' for t in teams)
    width = max(map(len, teams))
    entries = "".join(f"    {t:<{width}} = module.{label[t]}.projects\n" for t in teams)
    return f"{modules}locals {{\n  teams = {{\n{entries}  }}\n}}\n"


class Output:
    """The files to write, the team folders to create and what the instance has that the data cannot hold."""

    def __init__(self, root: Path, env: str) -> None:
        self.root = root
        self.adopt_file = root / "environments" / env / "adopt.auto.tfvars.json"
        self.teams_dir = root / "teams"
        self.files: dict[Path, Any] = {}
        self.counts: Counter[str] = Counter()  # what the report says was written
        self.left: dict[str, list[str]] = {}
        self.new_teams: set[str] = set()

    @cached_property
    def held(self) -> dict[str, Path]:
        """Project key => the file of a team folder that holds it."""
        files = self.teams_dir.glob("*/data/generated/*.json")
        return {load(file)["key"]: file for file in sorted(files)}

    def team_folders(self) -> list[str]:
        return sorted(file.parents[1].name for file in self.teams_dir.glob("*/data/outputs.tf") if not file.parents[1].name.startswith("_"))

    def put(self, path: Path, data: Any, kind: str, count: int = 1) -> None:
        self.files[path] = data
        self.counts[kind] += count

    def note(self, kind: str, text: str) -> None:
        self.left.setdefault(kind, []).append(text)

    def adopt(self, name: str, found: dict[str, str] | list[str], add: bool) -> None:
        """Replace one list of the adopt file, or add to it. The other lists stay as the file or this run has them."""
        path = self.adopt_file
        if path not in self.files:
            self.put(path, load(path) if path.is_file() else {}, "adopt file")
        lists = self.files[path].setdefault("adopt", {})
        if add:
            found = lists.get(name, {}) | found if isinstance(found, dict) else sorted({*lists.get(name, []), *found})
        lists[name] = found

    def place(self, key: str, team: str | None) -> Path:
        """The file of a project: the one of the team folder that holds it, else a free file in the folder of `team`."""
        if key in self.held:
            return self.held[key]
        if team is None:
            raise SystemExit(f"{key}: no team folder holds it; pass --team TEAM")
        if not (self.teams_dir / team / "data").is_dir():
            self.new_teams.add(team)
        n = 1
        while True:
            path = self.teams_dir / team / "data" / "generated" / f"{slug(key)}{'' if n == 1 else f'-{n}'}.json"
            if not path.exists() and path not in self.files:
                return path
            n += 1

    def team_defaults(self, path: Path) -> list[str]:
        """The attributes that the team of a project file has defaults for."""
        file = path.parents[1] / "defaults.json"
        return sorted(load(file)) if file.is_file() else []

    def flush(self) -> None:
        for team in self.new_teams:
            shutil.copytree(self.teams_dir / "_template" / "data", self.teams_dir / team / "data")
        for path, data in self.files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(dump(data))
        if self.new_teams:
            (self.teams_dir / "teams.tf").write_text(teams_tf(self.team_folders()))

    def report(self) -> str:
        lines = ["Wrote " + (", ".join(f"{n} {kind}" for kind, n in sorted(self.counts.items())) or "nothing")]
        if self.new_teams:
            lines.append("New team folders: " + ", ".join(sorted(self.new_teams)))
        if self.left:
            lines.append("Left as is")
        for kind, texts in sorted(self.left.items()):
            more = f", ... ({len(texts) - EXAMPLES} more)" if len(texts) > EXAMPLES else ""
            lines.append(f"  {kind}: {len(texts)}  e.g. " + "; ".join(texts[:EXAMPLES]) + more)
        return "\n".join(lines)
