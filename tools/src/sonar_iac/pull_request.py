"""The text of the pull request a data change becomes, as files a script hands to `gh` (tools/bin/gh-pull-request):
<dir>/title (one line) and <dir>/body.md. The tools write the text; no tool talks to GitHub."""

import os
from pathlib import Path

ISSUE_NUMBER = "ISSUE_NUMBER"


def write(directory: Path, title: str, body: str, issue: str | None = None) -> None:
    """issue: its number (default: $ISSUE_NUMBER); the body then ends with `Closes #<n>`."""
    issue = issue or os.environ.get(ISSUE_NUMBER, "")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "title").write_text(" ".join(title.split()) + "\n")
    (directory / "body.md").write_text(body.strip() + (f"\n\nCloses #{issue}" if issue else "") + "\n")
