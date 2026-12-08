from typing import Any

import pytest
import requests
from sonar_iac_bootstrap.fetch.sonarqube import active_rules, export_binding, export_measures, export_profiles
from sonar_iac_bootstrap.lib.sonar import Sonar

from sonar_iac.common import Json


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
    rules = active_rules(api, "q1")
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
