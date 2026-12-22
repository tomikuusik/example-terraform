import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]


def section(title: str) -> str:
    text = (REPO / "README.md").read_text()
    start = text.index(f"### {title}\n")
    return text[start:text.index("\n### ", start + 1)]


def tracked() -> list[str]:
    git = subprocess.run(["git", "-c", "safe.directory=*", "ls-files"], cwd=REPO, capture_output=True, text=True)
    if git.returncode != 0:
        pytest.skip("not a git checkout")
    return git.stdout.splitlines()


def test_the_layout_names_every_tracked_top_level_entry() -> None:
    layout = section("Repository layout").split("Generated files are committed")[0]
    first_column = " ".join(line.split("|")[1] for line in layout.splitlines() if line.startswith("| `"))
    named = {m.rstrip("/") for m in re.findall(r"`([^`]+)`", first_column)}
    top = {f.split("/")[0] for f in tracked()}
    assert top <= {n.split("/")[0] for n in named}, f"not in README's Repository layout: {sorted(top - {n.split('/')[0] for n in named})}"
    listed = {n for n in named if not re.search(r"[<*]", n)}
    assert all((REPO / n).exists() for n in listed), f"in the layout, not in the repository: {sorted(n for n in listed if not (REPO / n).exists())}"


def test_every_script_in_bin_is_named() -> None:
    layout = section("Repository layout")
    scripts = {Path(f).name for f in tracked() if f.startswith("scripts/")}
    missing = sorted(s for s in scripts if f"`{s}`" not in layout and f"`scripts/{s}`" not in layout)
    assert not missing, missing


def test_nothing_needs_the_bootstrap() -> None:
    """It is deletable as one folder and its task in mise.toml. The scripts find it with a glob."""
    naming = {f for f in tracked() if not f.startswith(("bootstrap/", "docs/")) and not f.endswith(".md") and "bootstrap" in (REPO / f).read_text()}
    assert naming <= {".gitattributes", "catalog-info.yaml", "mise.toml", "scripts/check", "scripts/test", "tests/test_export.py", "tests/test_layout.py"}


LINK = re.compile(r"(?<!!)\[(?:[^\[\]]|\[[^\]]*\])*\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6} (.+?)\s*$")


def anchors(text: str) -> set[str]:
    seen: dict[str, int] = {}
    fence = False
    for line in text.splitlines():
        fence ^= line.lstrip().startswith("```")
        m = None if fence else HEADING.match(line)
        if m:
            slug = re.sub(r"[^\w\- ]", "", m.group(1).replace("`", "").strip().lower()).replace(" ", "-")
            seen[slug] = seen.get(slug, -1) + 1
            if seen[slug]:
                seen[f"{slug}-{seen[slug]}"] = 0
    return set(seen)


def links(text: str) -> list[str]:
    out, fence = [], False
    for line in text.splitlines():
        fence ^= line.lstrip().startswith("```")
        if not fence:
            out += LINK.findall(re.sub(r"`[^`]*`", "", line))
    return out


def broken_links(root: Path, names: list[str]) -> list[str]:
    """The relative links of these Markdown files that name no file or no heading under root."""
    broken = []
    for name in names:
        for href in links((root / name).read_text()):
            if re.match(r"^[a-z][a-z+.-]*:", href) or href.startswith("/"):
                continue
            path, _, anchor = href.partition("#")
            target = ((root / name).parent / path if path else root / name).resolve()
            if root.resolve() not in target.parents and target != root.resolve():
                continue
            if not target.exists():
                broken.append(f"{name}: {href}")
            elif anchor and (target.is_dir() or target.suffix != ".md" or anchor not in anchors(target.read_text())):
                broken.append(f"{name}: {href}")
    return broken


def test_every_relative_markdown_link_resolves() -> None:
    broken = broken_links(REPO, [f for f in tracked() if f.endswith(".md") and not f.startswith("docs/work/")])
    assert not broken, broken


def test_every_page_of_the_docs_site_exists() -> None:
    """mkdocs.yml (the owner's Backstage builds it): index.md is README.md, copied at build time; the rest is in docs/."""
    nav = re.findall(r"^  - [^:]+: (\S+)$", (REPO / "mkdocs.yml").read_text(), re.M)
    assert nav[0] == "index.md" and len(nav) > 1
    assert not (REPO / "docs/index.md").exists(), "docs/index.md would replace README.md as the site's first page"
    assert all((REPO / "docs" / page).is_file() for page in nav[1:]), [p for p in nav[1:] if not (REPO / "docs" / p).is_file()]
