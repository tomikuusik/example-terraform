"""One command per kind: the whole kind, or the named objects of it."""

import json
import re
from pathlib import Path

import pytest

from bootstrap.tests.fakes import FakeApi, instance
from sonar_iac_bootstrap import kinds
from sonar_iac_bootstrap.sonar import Json
from sonar_iac_bootstrap.write import Output

REPO = Path(__file__).resolve().parents[2]


def two_gates() -> FakeApi:
    """The fake instance with portfolios, and a second custom gate."""
    api = instance(portfolios=True)
    api.routes["qualitygates/list"]["qualitygates"].append({"name": "Loose", "isBuiltIn": False, "isDefault": False})
    return api


def written(root: Path, name: str, api: FakeApi, *names: str, adopt_only: bool = False) -> tuple[Json, Json]:
    """The data file and the adopt lists after the command."""
    out = Output(root, "test")
    kinds.run(kinds.KINDS[name], api, out, list(names), adopt_only)
    out.flush()
    path = root / kinds.KINDS[name].file
    return json.loads(path.read_text()) if path.is_file() else {}, json.loads(out.adopt_file.read_text())["adopt"]


@pytest.mark.parametrize(("name", "adopted"), [
    ("gates", {"quality_gates": ["Loose", "Strict"]}),
    ("profiles", {"quality_profiles": {"java/Team Java": "p-team"}}),
    ("templates", {"permission_templates": {"Default template": "t1", "Acme": "t2"}}),
    ("applications", {"applications": ["app"]}),
    ("portfolios", {"portfolios": ["pf"]}),
])
def test_a_kind_writes_its_file_and_its_adopt_list(tmp_path: Path, name: str, adopted: Json) -> None:
    data, lists = written(tmp_path, name, two_gates())
    assert data and lists == adopted
    data, lists = written(tmp_path / "adopt-only", name, two_gates(), adopt_only=True)
    assert not data and lists == adopted


def test_a_named_object_is_added_to_the_others(tmp_path: Path) -> None:
    api = two_gates()
    written(tmp_path, "gates", api, "Strict")
    api.routes["qualitygates/show"] = {"conditions": []}
    data, lists = written(tmp_path, "gates", api, "Loose")
    assert data == {"Strict": {"is_default": False, "conditions": {"new_coverage": {"op": "LT", "threshold": "80"}}}, "Loose": {"is_default": False}}
    assert lists == {"quality_gates": ["Loose", "Strict"]}
    assert written(tmp_path, "gates", api, "Strict")[0]["Strict"] == {"is_default": False}, "an entry is replaced, not merged"


def test_a_named_profile_keeps_the_others_of_every_language(tmp_path: Path) -> None:
    path = tmp_path / kinds.KINDS["profiles"].file
    path.parent.mkdir(parents=True)
    path.write_text('{"java": {"Other": {}, "Team Java": {}}, "py": {"Team Py": {}}}')
    data, _ = written(tmp_path, "profiles", instance(), "java/Team Java")
    assert data["java"].keys() == {"Other", "Team Java"} and data["java"]["Team Java"]["built_in_parent"] == "Sonar way" and data["py"] == {"Team Py": {}}


@pytest.mark.parametrize("missing", ["Nope", "Sonar way"])
def test_an_unknown_or_built_in_name_stops_the_run(tmp_path: Path, missing: str) -> None:
    out = Output(tmp_path, "test")
    with pytest.raises(SystemExit, match=missing):
        kinds.run(kinds.KINDS["gates"], instance(), out, ["Strict", missing], False)
    assert out.files == {}


def test_the_root_module_imports_every_adopt_list() -> None:
    """OpenTofu ignores a list that the type of `adopt` lacks, without a warning: its objects would be created, not imported."""
    imports = (REPO / "environments/test/imports.tf").read_text()
    assert set(re.findall(r"var\.adopt\.(\w+)", imports)) == {"projects"} | {Path(kind.file).stem for kind in kinds.KINDS.values()}
