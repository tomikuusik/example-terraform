import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]


def page(path: str) -> str:
    return (REPO / "docs" / path).read_text()


def section(path: str, title: str) -> str:
    text = page(path)
    start = text.index(f"## {title}\n")
    end = text.find("\n## ", start + 1)
    return text[start:end if end > 0 else None]


def tracked() -> list[str]:
    git = subprocess.run(["git", "-c", "safe.directory=*", "ls-files"], cwd=REPO, capture_output=True, text=True)
    if git.returncode != 0:
        pytest.skip("not a git checkout")
    return git.stdout.splitlines()


def test_the_layout_names_every_tracked_top_level_entry() -> None:
    layout = page("reference/layout.md").split("Generated files are committed")[0]
    first_column = " ".join(line.split("|")[1] for line in layout.splitlines() if line.startswith("| `"))
    named = {m.rstrip("/") for m in re.findall(r"`([^`]+)`", first_column)}
    top = {f.split("/")[0] for f in tracked()}
    assert top <= {n.split("/")[0] for n in named}, f"not in docs/reference/layout.md: {sorted(top - {n.split('/')[0] for n in named})}"
    listed = {n for n in named if not re.search(r"[<*]", n)}
    assert all((REPO / n).exists() for n in listed), f"in the layout, not in the repository: {sorted(n for n in listed if not (REPO / n).exists())}"


def test_every_script_in_bin_is_named() -> None:
    layout = page("reference/layout.md")
    scripts = {Path(f).name for f in tracked() if f.startswith("bin/")}
    assert all(f"`{s}`" in layout for s in scripts), sorted(s for s in scripts if f"`{s}`" not in layout)


def test_the_ci_section_names_every_pinned_action() -> None:
    pinned = {m for f in tracked() if f.startswith(".github/workflows/") for m in re.findall(r"uses: ([\w-]+/[\w-]+)@([0-9a-f]{40})", (REPO / f).read_text())}
    table = set(re.findall(r"^\| `([\w-]+/[\w-]+)` \| `([0-9a-f]{40})` \| v[\d.]+ \|$", section("maintainer-guide/ci.md", "Run OpenTofu in CI"), re.M))
    assert pinned == table, f"in the workflows only: {sorted(pinned - table)}; in docs/maintainer-guide/ci.md only: {sorted(table - pinned)}"
