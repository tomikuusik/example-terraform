"""The type of a project is written twice, as the brief's layout asks: in data/schema/projects, which checks the data,
and in modules/project, which builds it. A type conversion drops an attribute that only one of them has without an
error, so the two must stay the same."""

import re
from pathlib import Path

REPO = Path(__file__).parents[1]


def object_type(path: str) -> list[str]:
    """The attribute lines of the first object({...}) in a file, without alignment."""
    body = re.search(r"object\(\{\n(.*?)\n\s*\}\)", (REPO / path).read_text(), re.S)
    assert body, f"{path}: no object type"
    return sorted(re.sub(r"\s+", " ", line.strip()) for line in body[1].splitlines() if line.strip())


def test_the_schema_and_the_project_module_have_the_same_project_type() -> None:
    assert object_type("data/schema/projects/variables.tf") == object_type("modules/project/variables.tf")
