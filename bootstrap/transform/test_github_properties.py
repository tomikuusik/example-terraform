from bootstrap.transform.github_properties import parse
from tools.lib.common import Json


def main() -> None:
    repos: list[Json] = [
        {"repository_full_name": "acme/pay", "properties": [{"property_name": "sof", "value": "SOF-1"},
                                                            {"property_name": "svc", "value": "42"}]},
        {"repository_full_name": "acme/none", "properties": [{"property_name": "other", "value": "x"}]},
        {"repository_full_name": "acme/multi", "properties": [{"property_name": "sof", "value": ["a", "b"]},
                                                              {"property_name": "svc", "value": None}]},
    ]
    got, problems = parse(repos, {"sof_code": "sof", "service_id": "svc"})
    assert got == {"acme:pay": {"sof_code": "SOF-1", "service_id": "42"}, "acme:none": {}, "acme:multi": {}}, got
    assert len(problems) == 1 and "acme/multi" in problems[0], problems


if __name__ == "__main__":
    main()
