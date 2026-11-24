import json
import subprocess
import tempfile
from pathlib import Path

BIN = Path(__file__).parent


def run(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(BIN / args[0]), *args[1:]], input=stdin, capture_output=True, text=True)


def change(address: str, actions: list[str], importing: bool = False, previous: str | None = None) -> dict[str, object]:
    return {
        "address": address,
        "type": address.split(".")[0],
        "previous_address": previous,
        "change": {"actions": actions, "importing": {"id": address} if importing else None},
    }


def main() -> None:
    for script in ("plan", "apply"):
        assert run(script).returncode == 2, script
        for env in ("nope", "../modules/stack", "main/../../modules"):
            r = run(script, env)
            assert r.returncode == 2 and "not an environment" in r.stderr, (script, env, r.stderr)

    plan = {"resource_changes": [
        change("project.a", ["create"]),
        change("project.b", ["create"]),
        change("project.c", ["update"], previous="old.c"),
        change("project.d", ["delete", "create"]),
        change("link.e", ["delete"]),
        change("link.f", ["forget"]),
        change("gate.g", ["no-op"], importing=True),
        change("gate.h", ["no-op"]),
        change("setting.i", ["no-op"]),
    ]}
    assert run("summary", stdin=json.dumps(plan)).stdout == (
        "| resource type | create | update | replace | delete | forget | import | move |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|\n"
        "| gate | 0 | 0 | 0 | 0 | 0 | 1 | 0 |\n"
        "| link | 0 | 0 | 0 | 1 | 1 | 0 | 0 |\n"
        "| project | 2 | 1 | 1 | 0 | 0 | 0 | 1 |\n"
        "| **total** | 2 | 1 | 1 | 1 | 1 | 1 | 1 |\n"
        "\n- replace `project.d`\n- delete `link.e`\n- forget `link.f`\n"
    ), run("summary", stdin=json.dumps(plan)).stdout
    assert run("summary", stdin=json.dumps({"resource_changes": [change("gate.h", ["no-op"])]})).stdout == "No changes.\n"
    assert run("summary", stdin="{}").stdout == "No changes.\n"

    assert run("check-tool-versions").returncode == 0, run("check-tool-versions").stderr
    with tempfile.TemporaryDirectory() as tmp:
        mise, dockerfile = Path(tmp, "mise.toml"), Path(tmp, "Dockerfile")
        mise.write_text('opentofu = "1.2.3"\n')
        dockerfile.write_text("ARG TOFU_VERSION=1.2.4\n")
        assert run("check-tool-versions", str(mise), str(dockerfile)).returncode == 1


if __name__ == "__main__":
    main()
