from bootstrap.lib.hcl import string


def main() -> None:
    assert string('Team "A"/B') == '"Team \\"A\\"/B"', "quotes escaped"
    assert string("x${y}%{z}é") == '"x$${y}%%{z}é"', "templates escaped, UTF-8 kept"


if __name__ == "__main__":
    main()
