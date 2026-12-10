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
    scripts = {Path(f).name for f in tracked() if f.startswith(("bin/", "tools/bin/"))}
    assert all(f"`{s}`" in layout for s in scripts), sorted(s for s in scripts if f"`{s}`" not in layout)


def test_the_ci_section_names_every_pinned_action() -> None:
    pinned = {m for f in tracked() if f.startswith(".github/workflows/") for m in re.findall(r"uses: ([\w-]+/[\w-]+)@([0-9a-f]{40})", (REPO / f).read_text())}
    table = set(re.findall(r"^\| `([\w-]+/[\w-]+)` \| `([0-9a-f]{40})` \| v[\d.]+ \|$", section("Run OpenTofu in CI"), re.M))
    assert pinned == table, f"in the workflows only: {sorted(pinned - table)}; in README only: {sorted(table - pinned)}"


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


def test_every_relative_markdown_link_resolves() -> None:
    broken = []
    for name in (f for f in tracked() if f.endswith(".md") and not f.startswith("docs/work/")):
        for href in links((REPO / name).read_text()):
            if re.match(r"^[a-z][a-z+.-]*:", href) or href.startswith("/"):
                continue
            path, _, anchor = href.partition("#")
            target = ((REPO / name).parent / path if path else REPO / name).resolve()
            if REPO.resolve() not in target.parents and target != REPO.resolve():
                continue
            if not target.exists():
                broken.append(f"{name}: {href}")
            elif anchor and (target.is_dir() or target.suffix != ".md" or anchor not in anchors(target.read_text())):
                broken.append(f"{name}: {href}")
    assert not broken, broken


def test_every_page_of_the_docs_site_exists() -> None:
    """mkdocs.yml (the owner's Backstage builds it): index.md is README.md, copied at build time; the rest is in docs/."""
    nav = re.findall(r"^  - [^:]+: (\S+)$", (REPO / "mkdocs.yml").read_text(), re.M)
    assert nav[0] == "index.md" and len(nav) > 1
    assert not (REPO / "docs/index.md").exists(), "docs/index.md would replace README.md as the site's first page"
    assert all((REPO / "docs" / page).is_file() for page in nav[1:]), [p for p in nav[1:] if not (REPO / "docs" / p).is_file()]
