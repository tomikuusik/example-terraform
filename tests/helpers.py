"""Text of fake data files, shared by the tests."""

from pathlib import Path

from sonar_iac.config import Config
from sonar_iac.repository import Repository


def at(root: Path) -> Repository:
    """What the tools take for the repository at root, in the default layout."""
    return Repository(Config(root=root))


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def gate(m: str, name: str, default: bool = False, threshold: str | None = None, exempt: str = "") -> str:
    cond = f'  conditions = [{{ metric = "new_coverage", op = "LT", threshold = "{threshold}" }}]\n' if threshold else ""
    return f'module "{m}" {{\n  name = "{name}"\n  is_default = {str(default).lower()}\n{cond}' + (f'  cleanup_exempt = "{exempt}"\n' if exempt else "") + "}\n"


def profile(m: str, name: str, language: str = "java", parent: str = "", default: bool = False) -> str:
    return f'module "{m}" {{\n  name = "{name}"\n  language = "{language}"\n  is_default = {str(default).lower()}\n' + (f"  parent = {parent}\n" if parent else "") + "}\n"


def project(key: str, gate: str = "", profiles: str = "") -> str:
    m = key.replace(":", "_")
    return f'module "{m}" {{\n  key = "{key}"\n' + (f"  quality_gate = {gate}\n" if gate else "") + (f"  quality_profiles = {profiles}\n" if profiles else "") + "}\n"
