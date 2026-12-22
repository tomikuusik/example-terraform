"""./export on a throwaway repository that holds the working tree: the copy has what it should and names nothing it lacks."""

import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from tests.test_layout import REPO, broken_links, tracked

KEPT = {".gitattributes", ".github", ".gitignore", ".mise.local.toml.example", ".tflint.hcl", "CODEOWNERS", "DESIGN.md", "Dockerfile", "README.md", "environments", "mise.toml", "modules",
        "platform", "scripts", "teams"}
FORBIDDEN = re.compile(
    r"bootstrap|testbed|backlog|backstage|iac-live|onboarding-example|\b(SQ|WS)-\d|~/ws|AGENTS|CLAUDE|catalog-info|mkdocs"
    r"|pytest|\bmypy\b|\bruff\b|shellcheck|\buv\b|scripts/test|tofu test|dev-only|export-ignore|\./export", re.I)

DATA = '{\n  "repositories": {\n    "acme/customer-agents": {\n      "stage": "dev-only"\n    }\n  }\n}\n'


def git(folder: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                   cwd=folder, check=True, capture_output=True)


@pytest.fixture(scope="module")
def source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("source")
    for name in (f for f in tracked() if (REPO / f).is_file()):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / name, root / name)
    (root / "teams/generated/github.json").write_text(DATA)
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")
    return root


@pytest.fixture(scope="module")
def copy(source: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("target") / "copy"
    subprocess.run([source / "export", target], check=True, capture_output=True)
    return target


def files(root: Path) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and ".terraform" not in p.parts)


def test_the_copy_has_the_expected_files_only(copy: Path) -> None:
    """A new top-level file: add it to KEPT, or give it an export-ignore line in .gitattributes."""
    assert {name.split("/")[0] for name in files(copy)} == KEPT
    assert not [name for name in files(copy) if "tests" in name.split("/")]
    scripts = {path.name for path in (copy / "scripts").iterdir()}
    assert scripts == {"apply", "check", "docker-run", "functions.sh", "plan"}
    assert all(os.access(copy / "scripts" / name, os.X_OK) for name in scripts - {"functions.sh"})


def test_the_copy_keeps_data_as_it_is(copy: Path) -> None:
    assert (copy / "teams/generated/github.json").read_text() == DATA


def test_the_copy_names_nothing_it_lacks(copy: Path) -> None:
    # A generated file is data: a repository or project may have any name.
    found = [f"{name}:{n}: {line.strip()[:120]}" for name in files(copy) if not name.endswith(".terraform.lock.hcl") and "generated" not in name.split("/")
             for n, line in enumerate((copy / name).read_text().splitlines(), 1) if FORBIDDEN.search(line)]
    assert not found, "\n".join(found)


def test_the_links_and_the_layout_table_of_the_copy_resolve(copy: Path) -> None:
    broken = broken_links(copy, [name for name in files(copy) if name.endswith(".md")])
    assert not broken, broken
    layout = (copy / "README.md").read_text().split("### Repository layout\n")[1].split("\n### ")[0]
    rows = " ".join(line.split("|")[1] for line in layout.splitlines() if line.startswith("| `"))
    named = [name for name in re.findall(r"`([^`]+)`", rows) if "<" not in name]
    assert named and all((copy / name).exists() for name in named), [name for name in named if not (copy / name).exists()]


def test_every_marked_block_is_closed() -> None:
    """An open block would drop the rest of its file from the copy."""
    for name in (f for f in tracked() if (REPO / f).is_file() and f not in ("export", "tests/test_export.py")):
        marks = re.findall(r"^\s*(?:#|<!--) dev-only:(start|end)", (REPO / name).read_text(), re.M)
        assert marks == ["start", "end"] * (len(marks) // 2), name


def test_the_image_has_the_tools_of_the_copy_in_the_same_versions(copy: Path) -> None:
    image = dict(re.findall(r"^COPY --from=\S+/([\w-]+):v?([\d.]+)", (copy / "Dockerfile").read_text(), re.M))
    assert image == tomllib.loads((copy / "mise.toml").read_text())["tools"]


def test_the_checks_of_the_copy_pass_without_a_token(copy: Path) -> None:
    env = {name: value for name, value in os.environ.items() if not name.startswith(("SONAR_", "TF_"))}
    result = subprocess.run([copy / "scripts/check"], capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.findall(r"^(\S+) +ok$", result.stdout, re.M) == ["tflint", "tofu-fmt", "tofu-validate", "teams"]


def test_a_folder_that_holds_something_is_refused(source: Path, tmp_path: Path) -> None:
    (tmp_path / "mine").write_text("keep")
    result = subprocess.run([source / "export", tmp_path], capture_output=True, text=True)
    assert result.returncode == 1 and "not an empty folder" in result.stderr
    assert [p.name for p in tmp_path.iterdir()] == ["mine"]
