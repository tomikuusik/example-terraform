import tempfile
from pathlib import Path

from tools.schemas import build_issue_form, collect


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        config, projects = Path(tmp, "config"), Path(tmp, "projects")
        for folder in (config / "quality_profiles", config / "quality_gates", config / "alm", config / "applications", projects / "s1", projects / "_triage"):
            folder.mkdir(parents=True)
        (config / "conventions.yaml").write_text("{}\n")
        d = collect(config, projects)
        assert d["teams"] == ["s1"], d["teams"]
        assert "_triage" not in build_issue_form(d)


if __name__ == "__main__":
    main()
