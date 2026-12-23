"""The HashiCorp style guide's rules that `tofu fmt` does not enforce, on every tracked .tf file."""

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parents[1]
ORDER = ["type", "description", "default", "sensitive", "nullable", "validation"]
BLOCK = re.compile(r'^(\w+)(?: "([^"]+)")*? \{\n(.*?)^\}', re.M | re.S)


def problems(name: str, text: str) -> list[str]:
    out = []
    blocks = [(m[1], re.findall(r'"([^"]+)"', m[0].split("{")[0])[-1:] or [""], m[3]) for m in BLOCK.finditer(text)]
    for kind, file in (("variable", "variables.tf"), ("output", "outputs.tf")):
        names = [label[0] for k, label, _ in blocks if k == kind]
        if names and name != file:
            out.append(f"{kind} {', '.join(names)}: belongs in {file}")
        if names != sorted(names):
            out.append(f"{kind} blocks are not in alphabetical order: {', '.join(names)}")
    for kind, label, body in blocks:
        args = re.findall(r"^  (\w+)(?: +=| \{)", body, re.M)
        if kind == "variable" and args != sorted(args, key=ORDER.index):
            out.append(f"variable {label[0]}: {', '.join(args)} - the order is {', '.join(ORDER)}")
        if kind in ("resource", "data", "module") and "depends_on" in args and args[-1] != "depends_on":
            out.append(f"{kind} {label[0]}: depends_on is not last")
        if kind in ("resource", "data", "module") and args and {"count", "for_each"} & set(args[1 if kind == "module" else 0:][1:]):
            out.append(f"{kind} {label[0]}: count / for_each is not first")
    return out


def test_tracked_tf_files_follow_the_style_guide() -> None:
    tracked = subprocess.run(["git", "-C", str(REPO), "-c", "safe.directory=*", "ls-files", "--", "*.tf"], capture_output=True, text=True).stdout.split()
    found = {f: p for f in tracked if not (REPO / f).is_symlink() and (p := problems(Path(f).name, (REPO / f).read_text()))}
    assert found == {}


def test_problems_names_each_departure() -> None:
    assert problems("variables.tf", 'variable "b" {\n  description = "x"\n  type        = string\n}\n\nvariable "a" {\n  type = string\n}\n') == [
        "variable blocks are not in alphabetical order: b, a", "variable b: description, type - the order is " + ", ".join(ORDER)]
    assert problems("main.tf", 'output "o" {\n  value = 1\n}\n\nmodule "m" {\n  source     = "./m"\n  depends_on = [module.x]\n  a          = 1\n}\n') == [
        "output o: belongs in outputs.tf", "module m: depends_on is not last"]
    assert problems("main.tf", 'resource "t" "n" {\n  name     = "x"\n  for_each = var.x\n}\n') == ["resource n: count / for_each is not first"]


@pytest.mark.parametrize("module", ["project", "application", "portfolio"])
def test_what_leaves_an_environment_is_forgotten(module: str) -> None:
    """An environment may stop managing a team at any time, so nothing of these modules may be destroyed but webhooks, links and the access of a group."""
    text = "".join(path.read_text() for path in (REPO / "modules" / module).glob("*.tf"))
    resources = re.findall(r'^resource "(\w+)" "\w+" \{\n(.*?)^\}', text, re.M | re.S)
    assert resources and [kind for kind, body in resources if not re.search(r"^    destroy += false$", body, re.M)] == (["sonarqube_webhook", "sonarqube_project_links", "sonarqube_permissions"] if module == "project" else [])


@pytest.mark.parametrize("module", ["project", "quality_profiles"])
def test_a_new_name_replaces_nothing(module: str) -> None:
    """With destroy = false a replacement is not refused: OpenTofu forgets the object and creates a second one."""
    assert re.search(r"^    ignore_changes += \[name\b", (REPO / "modules" / module / "main.tf").read_text(), re.M)


def test_a_new_visibility_replaces_the_access() -> None:
    """In place, the apply fails when a project becomes public, and the CI group sees one that becomes private. A mock provider shows neither."""
    body = re.search(r'^resource "sonarqube_permissions" "this" \{\n(.*?)^\}', (REPO / "modules/project/extras.tf").read_text(), re.M | re.S)
    assert body and "replace_triggered_by = [sonarqube_project.this.visibility]" in body[1]
