"""The attributes of a project are written twice, because the values and modules/ never refer to each other: as the object type of teams/_schema,
which checks the data, and as the variables of modules/project, which builds it. The two must stay the same. A root
module passes each value on by name, so every module call must name every variable of its module."""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]
ROOTS = sorted((REPO / "environments").glob("*/main.tf"))


def schema_attributes() -> dict[str, str]:
    """Attribute => type of the first object({...}) in the schema."""
    body = re.search(r"object\(\{\n(.*?)\n\s*\}\)", (REPO / "teams/_schema/variables.tf").read_text(), re.S)
    assert body, "teams/_schema/variables.tf: no object type"
    return dict(re.findall(r"^\s*(\w+)\s*= (.+)$", body[1], re.M))


def variables(module: str) -> dict[str, str]:
    """Variable => type of a module, written as an object attribute: optional(...) when it has a default."""
    out = {}
    for name, body in re.findall(r'^variable "(\w+)" \{\n(.*?)^\}', (REPO / "modules" / module / "variables.tf").read_text(), re.M | re.S):
        args = dict(re.findall(r"^  (\w+) += (.+)$", body, re.M))
        default = args.get("default")
        out[name] = args["type"] if default is None else f"optional({args['type']}{'' if default == 'null' else f', {default}'})"
    return out


def test_the_schema_and_the_project_module_have_the_same_attributes() -> None:
    assert variables("project") == {"key": "string", **schema_attributes()}


def test_the_schema_and_the_project_module_have_the_same_tiers() -> None:
    tiers = re.search(r"tiers = \{\n(.*?)\n  \}", (REPO / "modules/project/access.tf").read_text(), re.S)
    listed = re.search(r"keys\(project\.access\), \[(.*?)\]", (REPO / "teams/_schema/variables.tf").read_text())
    assert tiers and listed and re.findall(r"^    (\w+) ", tiers[1], re.M) == re.findall(r'"(\w+)"', listed[1])


@pytest.mark.parametrize("module", ["project", "application", "portfolio"])
@pytest.mark.parametrize("root", ROOTS, ids=lambda path: path.parent.name)
def test_a_root_module_passes_every_value_to_the_variable_of_its_name(root: Path, module: str) -> None:
    call = re.search(rf'^module "{module}" \{{\n(.*?)^\}}', root.read_text(), re.M | re.S)
    assert call, f"{root}: no module {module}"
    passed = dict(re.findall(r"^  (\w+) += (.+)$", call[1], re.M))
    for name in variables(module):
        expected = ("each.key",) if name == "key" else (f"each.value.{name}", f'lookup(each.value, "{name}", null)')
        assert passed.get(name) in expected, f"{root.relative_to(REPO)}: module.{module} {name} = {passed.get(name)}"
