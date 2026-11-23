from typing import Any

import requests

from bootstrap.fetch.sonarqube import export_binding, export_measures
from bootstrap.lib.sonar import Sonar
from tools.lib.common import Json


class FakeSonar(Sonar):
    """Offline Sonar: get() pages through canned lists, in either response style."""

    def __init__(self, items: dict[str, list[Any]], top_level_total: bool = False):
        super().__init__("http://127.0.0.1:9", "fake")
        self.items, self.top_level_total = items, top_level_total

    def get(self, path: str, **params: Any) -> Json:
        page, ps = int(params.get("p", 1)), int(params.get("ps", 100))
        rows = self.items[path]
        d: Json = {"items": rows[(page - 1) * ps:page * ps]}
        return d | ({"total": len(rows), "p": page, "ps": ps} if self.top_level_total else {"paging": {"pageIndex": page, "pageSize": ps, "total": len(rows)}})


def main() -> None:
    for top in (False, True):
        for n in (0, 1, 500, 1201):
            api = FakeSonar({"x": list(range(n))}, top)
            assert api.pages("x", "items", ps=500) == list(range(n)), (top, n)

    calls: list[Json] = []

    class Measures(Sonar):
        def get(self, path: str, **params: Any) -> Json:
            calls.append({"path": path} | params)
            return {"measures": [{"component": k, "metric": "ncloc", "value": "1"} for k in params["projectKeys"].split(",")]}

    keys = [f"k{i}" for i in range(250)]
    assert [m["component"] for m in export_measures(Measures("http://127.0.0.1:9", "t"), keys)] == keys
    assert [len(c["projectKeys"].split(",")) for c in calls] == [100, 100, 50] and calls[0]["metricKeys"] == "ncloc,violations", calls

    # SQ-48: only the "not bound" 404 means no binding; every other failure is recorded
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

    not_bound = '{"errors":[{"msg":"Project \'k\' is not bound to any DevOps Platform"}]}'
    assert export_binding(Binding(200, ""), "k") == {"binding": {"key": "gh", "alm": "github"}}
    assert export_binding(Binding(404, not_bound), "k") == {"binding": None}
    for status, text in ((404, '{"errors":[{"msg":"Project \'k\' not found"}]}'), (403, "Insufficient privileges"), (400, "bad")):
        assert export_binding(Binding(status, text), "k") == {"binding_error": f"HTTP {status} {text}"}, status


if __name__ == "__main__":
    main()
