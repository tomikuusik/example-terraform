from sonar_iac.cleanup_issues import actions, body, marker, title
from sonar_iac.common import Json


def cand(cid: str, rule: str = "unused", **kw: str) -> Json:
    kind, _, rest = cid.partition(":")
    return {"id": cid, "kind": kind, "name": rest.title(), "rule": rule, "evidence": "no project uses it",
            "file": f"data/{rest}.yaml", "folder": "", "merge_into": ""} | kw


STRICT, DUP, GONE = cand("gate:strict"), cand("gate:copy", "duplicate", merge_into="strict"), cand("project:A:z", "unmanaged", name="", file="")


def test_title_and_body() -> None:
    assert body(STRICT).startswith(marker("gate:strict") + "\n") and "approved-cleanup" in body(STRICT)
    assert "merge it into `strict`" in body(DUP) and "can't act on it" in body(GONE)
    assert title(GONE) == "Cleanup: project A:z (unmanaged)", "no name: the key"


def test_actions() -> None:
    existing = [
        {"number": 1, "title": title(STRICT), "body": body(STRICT).replace("\n", "\r\n")},
        {"number": 2, "title": "old", "body": marker("gate:copy") + "\nold evidence"},
        {"number": 3, "title": "x", "body": marker("profile:java/lone")},
        {"number": 4, "title": "x", "body": marker("gate:strict")},
        {"number": 5, "title": "hand-made", "body": "no marker"},
        {"number": 6, "title": "x", "body": None},
    ]
    exempt = [{"id": "profile:java/lone", "reason": "audit", "until": "2026-12-31"}]
    got = actions([STRICT, DUP, GONE], exempt, existing)
    assert [(a["action"], a.get("number")) for a in got] == [("close", 3), ("close", 4), ("update", 2), ("create", None)], got
    assert got[0]["comment"] == "No longer a cleanup candidate (exempt until 2026-12-31: audit)." and got[1]["comment"] == "Duplicate of #1."
    assert got[3]["title"] == title(GONE) and got[3]["body"] == body(GONE)
    assert "the scan no longer lists it" in actions([], [], existing[1:2])[0]["comment"]
