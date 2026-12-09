from pathlib import Path

import pytest

from sonar_iac.common import Json
from sonar_iac.issue_actions import ACTIONS, Action, Context, Request, RequestError, Result, action
from sonar_iac.issue_form import KEEP, build_issue_form, collect
from sonar_iac.issue_to_project import apply_request
from tools.tests.helpers import at


def test_the_form_and_the_command_know_the_same_actions(repo: Path, platform: Json) -> None:
    assert list(ACTIONS) == ["create", "update", "rename", "move", "delete", "team"]
    form = build_issue_form(collect(at(repo)))
    assert all(f"\n    - {name}\n" in form for name in ACTIONS), form
    with pytest.raises(RequestError, match="action must be one of create, update, rename, move, delete, team, got 'drop'"):
        apply_request({"action": "drop"}, at(repo))


def test_a_new_action_is_one_handler(repo: Path, platform: Json) -> None:
    @action
    class Archive(Action):
        name = "archive"

        def run(self, request: Request, ctx: Context) -> Result:
            return Result(self.name, request.answer("key"), ctx.repo.root / "archived", "noted")

    try:
        assert apply_request({"action": "archive", "key": " my-org:x "}, at(repo)) == ("archive", "my-org:x", repo / "archived", "noted")
        assert "\n    - archive\n" in build_issue_form(collect(at(repo))), "the form offers it"
    finally:
        del ACTIONS["archive"]


def test_request_answers() -> None:
    r = Request({"a": " x ", "b": "_No response_", "c": "None", "d": KEEP, "e": None, "f": 3})
    assert [r.answer(k) for k in "abcdefg"] == ["x", "", "", "", "", "", ""]


def test_create_refuses_a_key_in_a_catch_all_map(repo: Path, platform: Json) -> None:
    (repo / "data/projects/team_x").mkdir()
    (repo / "environments/prod/unmanaged.auto.tfvars.json").write_text('{"unmanaged": {"my-org:old": {"name": "Old", "visibility": "private"}}}')
    with pytest.raises(RequestError, match=r"my-org:old is a SonarQube project not onboarded yet \(the catch-all of environments/prod\).*promote"):
        apply_request({"action": "create", "team": "team_x", "key": "my-org:old", "name": "Old"}, at(repo))
    assert not list((repo / "data/projects/team_x").iterdir()), "nothing written"
