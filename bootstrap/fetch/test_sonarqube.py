from typing import Any

from bootstrap.fetch.sonarqube import active_rules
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
        d: Json = {"rules" if path == "rules/search" else "items": rows[(page - 1) * ps:page * ps]}
        if path == "rules/search":
            d["actives"] = {r["key"]: [{"qProfile": params["qprofile"], "severity": "MAJOR"}] for r in d["rules"]}
        return d | ({"total": len(rows), "p": page, "ps": ps} if self.top_level_total else {"paging": {"pageIndex": page, "pageSize": ps, "total": len(rows)}})


def main() -> None:
    for top in (False, True):
        for n in (0, 1, 500, 1201):
            api = FakeSonar({"x": list(range(n)), "rules/search": [{"key": f"r:{i}"} for i in range(n)]}, top)
            assert api.pages("x", "items", ps=500) == list(range(n)), (top, n)
            assert len(active_rules(api, "q1")) == n, (top, n)


if __name__ == "__main__":
    main()
