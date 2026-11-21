from bootstrap.fetch.github import gh_command


def main() -> None:
    cmd = gh_command("my-org", "github.example.com")
    assert cmd[:4] == ["gh", "api", "--method", "GET"], cmd
    assert not {"-f", "-F", "--field", "--raw-field", "--input"} & set(cmd), cmd
    assert cmd[-1] == "orgs/my-org/properties/values?per_page=100" and "github.example.com" in cmd
    repos = gh_command("my-org", "github.com", "repos")
    assert repos[:4] == ["gh", "api", "--method", "GET"] and repos[-1] == "orgs/my-org/repos?per_page=100", repos


if __name__ == "__main__":
    main()
