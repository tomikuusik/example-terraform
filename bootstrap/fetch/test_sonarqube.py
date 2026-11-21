from typing import Any

from bootstrap.fetch.sonarqube import export_measures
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


if __name__ == "__main__":
    main()
