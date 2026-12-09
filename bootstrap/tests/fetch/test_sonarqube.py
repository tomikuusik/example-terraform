import json
from pathlib import Path
from typing import Any

import pytest
import requests
from sonar_iac_bootstrap.fetch.sonarqube import active_rules, export_all, export_binding, export_measures, export_profiles, write_json
from sonar_iac_bootstrap.lib.sonar import Sonar

from sonar_iac.common import Json

PROFILE = {"key": "q1", "name": "My Java", "language": "java"}


class FakeSonar(Sonar):
    """Offline Sonar: get() pages through canned lists, in either response style."""

    def __init__(self, items: dict[str, list[Any]], top_level_total: bool = False):
        super().__init__("http://127.0.0.1:9", "fake")
        self.items, self.top_level_total = items, top_level_total

    def get(self, path: str, **params: Any) -> Json:
        page, ps = int(params.get("p", 1)), int(params.get("ps", 100))
        rows = self.items[path]
        d: Json = {"rules" if path == "rules/search" else "items": rows[(page - 1) * ps:page * ps]}
        if path == "rules/search":
            d["actives"] = {r["key"]: [{"qProfile": "other", "severity": "INFO"}, {"qProfile": params["qprofile"], "severity": "MAJOR"}] for r in d["rules"]}
        return d | ({"total": len(rows), "p": page, "ps": ps} if self.top_level_total else {"paging": {"pageIndex": page, "pageSize": ps, "total": len(rows)}})


@pytest.mark.parametrize("top", [False, True])
@pytest.mark.parametrize("n", [0, 1, 500, 1201])
def test_pages_in_both_response_styles(top: bool, n: int) -> None:
    api = FakeSonar({"x": list(range(n))}, top)
    assert api.pages("x", "items", ps=500) == list(range(n)), (top, n)
    api = FakeSonar({"rules/search": [{"key": f"r:{i}"} for i in range(n)]}, top)
    rules = active_rules(api, PROFILE)
    assert len(rules) == n and all(a["severity"] == "MAJOR" for a in rules.values()), (top, n)


def test_export_profiles_reads_rules_of_managed_profiles_and_their_parents() -> None:
    asked: list[str] = []

    class Profiles(Sonar):
        def get(self, path: str, **params: Any) -> Json:
            if path == "qualityprofiles/search":
                return {"profiles": [{"key": "sw", "isBuiltIn": True}, {"key": "other", "isBuiltIn": True},
                                     {"key": "mine", "isBuiltIn": False, "parentKey": "sw", "name": "Mine", "language": "java"}]}
            if path == "rules/search":
                asked.append(params["qprofile"])
                return {"rules": [], "actives": {}, "paging": {"total": 0}}
            return {"groups": [], "users": [], "paging": {"total": 0}}

    profiles = export_profiles(Profiles("http://127.0.0.1:9", "t"))
    assert sorted(asked) == ["mine", "sw"] and "active_rules" not in profiles[1], "managed profiles and their parents only"


def test_export_profiles_without_rules_asks_neither_rules_search_nor_rules_show() -> None:
    asked: list[str] = []

    class Profiles(Sonar):
        def get(self, path: str, **params: Any) -> Json:
            asked.append(path)
            if path == "qualityprofiles/search":
                return {"profiles": [{"key": "sw", "isBuiltIn": True}, {"key": "mine", "isBuiltIn": False, "parentKey": "sw", "name": "Mine", "language": "java"}]}
            return {"groups": [], "users": [], "paging": {"total": 0}}

    profiles = export_profiles(Profiles("http://127.0.0.1:9", "t"), rules=False)
    assert not any(a.startswith("rules/") for a in asked) and not any("active_rules" in p for p in profiles), asked
    assert profiles[1]["groups"] == [], "the editors are still fetched"


def test_export_measures_asks_100_keys_at_a_time() -> None:
    calls: list[Json] = []

    class Measures(Sonar):
        def get(self, path: str, **params: Any) -> Json:
            calls.append({"path": path} | params)
            return {"measures": [{"component": k, "metric": "ncloc", "value": "1"} for k in params["projectKeys"].split(",")]}

    keys = [f"k{i}" for i in range(250)]
    assert [m["component"] for m in export_measures(Measures("http://127.0.0.1:9", "t"), keys)] == keys
    assert [len(c["projectKeys"].split(",")) for c in calls] == [100, 100, 50] and calls[0]["metricKeys"] == "ncloc,violations", calls


class Binding(Sonar):
    def __init__(self, status: int, text: str):
        super().__init__("http://127.0.0.1:9", "t")
        self.status, self.text = status, text

    def get(self, path: str, **params: Any) -> Json:
        if self.status == 200:
            return {"key": "gh", "alm": "github"}
        r = requests.Response()
        r.status_code, r._content = self.status, self.text.encode()
        raise requests.HTTPError(response=r)


def test_export_binding() -> None:
    not_bound = '{"errors":[{"msg":"Project \'k\' is not bound to any DevOps Platform"}]}'
    assert export_binding(Binding(200, ""), "k") == {"binding": {"key": "gh", "alm": "github"}}
    assert export_binding(Binding(404, not_bound), "k") == {"binding": None}


@pytest.mark.parametrize(("status", "text"), [(404, '{"errors":[{"msg":"Project \'k\' not found"}]}'), (403, "Insufficient privileges"), (400, "bad")])
def test_export_binding_keeps_an_unreadable_binding_as_an_error(status: int, text: str) -> None:
    assert export_binding(Binding(status, text), "k") == {"binding_error": f"HTTP {status} {text}"}, status


class Rules(Sonar):
    """rules/search answers `search_actives`; rules/show answers `shown`."""

    def __init__(self, search_actives: Any, shown: list[Json] | None, total: int = 1):
        super().__init__("http://127.0.0.1:9", "t")
        self.search_actives, self.shown, self.total = search_actives, shown, total
        self.asked: list[str] = []

    def get(self, path: str, **params: Any) -> Json:
        self.asked.append(path)
        if path == "rules/search":
            d: Json = {"rules": [{"key": "java:S1", "severity": "MAJOR", "params": [{"key": "max", "defaultValue": "5"}]}],
                       "paging": {"total": self.total}}
            return d | ({} if self.search_actives is None else {"actives": self.search_actives})
        assert path == "rules/show" and params == {"key": "java:S1", "actives": "true"}, (path, params)
        return {"rule": {}} | ({} if self.shown is None else {"actives": self.shown})


SHOWN: list[Json] = [{"qProfile": "other", "severity": "INFO"}, {"qProfile": "q1", "severity": "CRITICAL", "inherit": "OVERRIDES", "params": [{"key": "max", "value": "7"}]}]


@pytest.mark.parametrize("actives", [None, {}, {"java:S1": []}, {"java:S1": [{"severity": "INFO"}]}, {"java:S1": [{"qProfile": "other", "severity": "INFO"}]}],
                         ids=["no actives", "no entry for the rule", "empty entry", "entry without qProfile", "other profile only"])
def test_active_rules_falls_back_to_rules_show(actives: Any) -> None:
    api = Rules(actives, SHOWN)
    assert active_rules(api, PROFILE) == {"java:S1": {"severity": "CRITICAL", "params": {"max": "7"}, "inherit": "OVERRIDES",
                                                      "default_severity": "MAJOR", "default_params": {"max": "5"}}}
    assert api.asked == ["rules/search", "rules/show"]


def test_active_rules_does_not_ask_rules_show_when_search_has_the_activation() -> None:
    api = Rules({"java:S1": [{"qProfile": "q1", "severity": "BLOCKER"}]}, None)
    assert active_rules(api, PROFILE)["java:S1"]["severity"] == "BLOCKER" and api.asked == ["rules/search"]


@pytest.mark.parametrize("shown", [None, [], [{"qProfile": "other"}], [{"severity": "INFO"}]])
def test_active_rules_stops_when_the_activation_is_nowhere(shown: list[Json] | None) -> None:
    with pytest.raises(SystemExit) as e:
        active_rules(Rules(None, shown), PROFILE)
    msg = str(e.value)
    assert all(x in msg for x in ("My Java", "java", "q1", "java:S1", "rules/show?key=java:S1&actives=true")), msg


def test_active_rules_stops_beyond_the_search_window() -> None:
    with pytest.raises(SystemExit, match=r"My Java.*q1.*10001 active rules"):
        active_rules(Rules(None, None, total=10_001), PROFILE)


class Instance(Sonar):
    """A tiny instance of two projects, one unreadable; records the paths asked."""

    def __init__(self) -> None:
        super().__init__("http://127.0.0.1:9", "t")
        self.asked: list[str] = []

    def get(self, path: str, **params: Any) -> Json:
        self.asked.append(path)
        answers: dict[str, Json] = {"projects/search": {"components": [{"key": "a", "lastAnalysisDate": "d"}, {"key": "b"}], "paging": {"total": 2}},
                "measures/search": {"measures": [{"component": k} for k in params.get("projectKeys", "").split(",")]},
                "qualityprofiles/search": {"profiles": []}, "qualitygates/list": {"qualitygates": []},
                "permissions/search_templates": {"permissionTemplates": []},
                "settings/list_definitions": {"definitions": []}, "settings/values": {"settings": []}, "navigation/global": {},
                "plugins/installed": {"plugins": []}, "components/show": {"component": {"name": "n"}},
                "qualitygates/get_by_project": {"qualityGate": {}}, "project_links/search": {"links": []},
                }
        return answers.get(path, {"groups": [], "users": [], "paging": {"total": 0}})

    def get_or_none(self, path: str, **params: Any) -> Json | None:
        return None if path == "components/show" and params["component"] == "b" else (None if path == "components/search" else self.get(path, **params))


def test_export_all_writes_each_area_and_skip_existing_keeps_files(tmp_path: Path) -> None:
    api = Instance()
    export_all(api, 1, tmp_path)
    assert sorted(f.name for f in tmp_path.iterdir()) == sorted(
        ["projects.json", "unreadable.json", "unreadable_bindings.json", "instance.json", "permissions.json", "quality_gates.json",
         "quality_profiles.json", "alm.json", "measures.json", "applications.json", "portfolios.json"])
    assert json.loads((tmp_path / "unreadable.json").read_text()) == ["b"]
    assert [p["key"] for p in json.loads((tmp_path / "projects.json").read_text())] == ["a"]

    (tmp_path / "measures.json").unlink()
    (tmp_path / "instance.json").write_text('"kept"')
    again = Instance()
    export_all(again, 1, tmp_path, skip_existing=True)
    assert "projects/search" not in again.asked and "components/show" not in again.asked, again.asked
    assert (tmp_path / "instance.json").read_text() == '"kept"'
    assert [m["component"] for m in json.loads((tmp_path / "measures.json").read_text())] == ["a", "b"]


def test_export_all_refetches_projects_when_one_of_their_files_is_missing(tmp_path: Path) -> None:
    export_all(Instance(), 1, tmp_path)
    (tmp_path / "unreadable_bindings.json").unlink()
    api = Instance()
    export_all(api, 1, tmp_path, skip_existing=True)
    assert "projects/search" in api.asked and (tmp_path / "unreadable_bindings.json").exists()


def test_a_failed_fetch_keeps_the_finished_areas(tmp_path: Path) -> None:
    class Failing(Instance):
        def get(self, path: str, **params: Any) -> Json:
            if path == "qualityprofiles/search" and "project" not in params:
                raise RuntimeError("boom")
            return super().get(path, **params)

    with pytest.raises(RuntimeError):
        export_all(Failing(), 1, tmp_path)
    assert (tmp_path / "projects.json").exists() and (tmp_path / "instance.json").exists() and not (tmp_path / "measures.json").exists()


def test_write_json_is_atomic(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "x.json"
    write_json(target, {"a": 1})
    assert json.loads(target.read_text()) == {"a": 1} and [f.name for f in tmp_path.iterdir()] == ["x.json"]

    def crash(self: Path, target: Any) -> Path:
        raise OSError("crash before the rename")

    monkeypatch.setattr(Path, "replace", crash)
    with pytest.raises(OSError):
        write_json(target, {"a": 2})
    assert json.loads(target.read_text()) == {"a": 1}, "the old file is untouched"


class Plsql(Sonar):
    """The owner's case: `actives` exists but has no key for plsql:S2278; rules/show has the activation or not."""

    def __init__(self, shown: list[Json]):
        super().__init__("http://127.0.0.1:9", "t")
        self.shown = shown

    def get(self, path: str, **params: Any) -> Json:
        if path == "rules/search":
            return {"rules": [{"key": "plsql:S1"}, {"key": "plsql:S2278"}], "paging": {"total": 2},
                    "actives": {"plsql:S1": [{"qProfile": "q1", "severity": "MINOR"}]}}
        assert (path, params["key"]) == ("rules/show", "plsql:S2278")
        return {"actives": self.shown}


def test_active_rules_with_actives_lacking_the_rule_key_uses_rules_show() -> None:
    rules = active_rules(Plsql([{"qProfile": "q1", "severity": "BLOCKER", "inherit": "INHERITED"}]), PROFILE)
    assert rules["plsql:S1"]["severity"] == "MINOR" and rules["plsql:S2278"]["severity"] == "BLOCKER" and rules["plsql:S2278"]["inherit"] == "INHERITED"


def test_active_rules_names_the_rule_when_rules_show_has_no_activation_either() -> None:
    with pytest.raises(SystemExit, match=r"plsql:S2278.*rules/show"):
        active_rules(Plsql([]), PROFILE)
