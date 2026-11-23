from tools.cleanup_issues import actions, body, marker, title
from tools.lib.common import Json


def cand(cid: str, rule: str = "unused", **kw: str) -> Json:
    kind, _, rest = cid.partition(":")
    return {"id": cid, "kind": kind, "name": rest.title(), "rule": rule, "evidence": "no project uses it",
            "file": f"config/{rest}.yaml", "folder": "", "merge_into": ""} | kw


def main() -> None:
    strict, dup, gone = cand("gate:strict"), cand("gate:copy", "duplicate", merge_into="strict"), cand("project:A:z", "unmanaged", name="", file="")
    assert body(strict).startswith(marker("gate:strict") + "\n") and "approved-cleanup" in body(strict)
    assert "merge it into `strict`" in body(dup) and "can't act on it" in body(gone)
    assert title(gone) == "Cleanup: project A:z (unmanaged)", "no name: the key"
    existing = [
        {"number": 1, "title": title(strict), "body": body(strict).replace("\n", "\r\n")},  # GitHub stores CRLF: unchanged
        {"number": 2, "title": "old", "body": marker("gate:copy") + "\nold evidence"},
        {"number": 3, "title": "x", "body": marker("profile:java/lone")},
        {"number": 4, "title": "x", "body": marker("gate:strict")},
        {"number": 5, "title": "hand-made", "body": "no marker"},
        {"number": 6, "title": "x", "body": None},
    ]
    exempt = [{"id": "profile:java/lone", "reason": "audit", "until": "2026-12-31"}]
    got = actions([strict, dup, gone], exempt, existing)
    assert [(a["action"], a.get("number")) for a in got] == [("close", 3), ("close", 4), ("update", 2), ("create", None)], got
    assert got[0]["comment"] == "No longer a cleanup candidate (exempt until 2026-12-31: audit)." and got[1]["comment"] == "Duplicate of #1."
    assert got[3]["title"] == title(gone) and got[3]["body"] == body(gone)
    assert "the scan no longer lists it" in actions([], [], existing[1:2])[0]["comment"]


if __name__ == "__main__":
    main()
