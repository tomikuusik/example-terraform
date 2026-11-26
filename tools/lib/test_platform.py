from tools.lib.platform import overlay


def main() -> None:
    base = {"settings": {"a": "1", "b": "2"}, "standard_tags": ["x"], "new_code_period": {"type": "PREVIOUS_VERSION"}, "sonar_host": "h"}
    env = {"settings": {"b": None, "c": "3"}, "standard_tags": ["y"], "new_code_period": None, "alm": {"gh": {"managed": False}, "no": None}}
    assert overlay(base, env) == {
        "settings": {"a": "1", "c": "3"}, "standard_tags": ["y"], "new_code_period": {"type": "PREVIOUS_VERSION"},
        "sonar_host": "h", "alm": {"gh": {"managed": False}},
    }, "maps by key (null removes), lists replace, null keeps the base"
    assert overlay({}, {}) == {}


if __name__ == "__main__":
    main()
