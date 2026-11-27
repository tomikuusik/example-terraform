import json
import os
import subprocess
import tempfile
from pathlib import Path

BIN = Path(__file__).parent
USAGE = BIN.parent / ".github" / "scripts" / "sonar-usage.sh"
# Stands in for curl: N projects (FAKE_TOTAL), each with 10 lines of code; projects/search page FAKE_FAIL fails.
FAKE_CURL = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
data = dict(a.split("=", 1) for a in args if "=" in a and not a.startswith("http"))
keys = [f"k{i}" for i in range(int(os.environ["FAKE_TOTAL"]))]
if any(a.endswith("/api/projects/search") for a in args):
    if data["p"] == os.environ.get("FAKE_FAIL"):
        sys.exit(22)
    page = keys[(int(data["p"]) - 1) * 500:int(data["p"]) * 500]
    print(json.dumps({"components": [{"key": k, "name": k.upper()} for k in page]}))
else:
    print(json.dumps({"measures": [{"component": k, "value": "10"} for k in data["projectKeys"].split(",")]}))
"""


def run(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(BIN / args[0]), *args[1:]], input=stdin, capture_output=True, text=True)


def change(address: str, actions: list[str], importing: bool = False, previous: str | None = None) -> dict[str, object]:
    return {
        "address": address,
        "type": address.split(".")[0],
        "previous_address": previous,
        "change": {"actions": actions, "importing": {"id": address} if importing else None},
    }


def usage(total: int, fail: str = "") -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as tmp:
        curl = Path(tmp, "curl")
        curl.write_text(FAKE_CURL)
        curl.chmod(0o755)
        env = os.environ | {"PATH": f"{tmp}:{os.environ['PATH']}", "SONAR_HOST": "https://sq/", "SONAR_TOKEN": "t",
                            "FAKE_TOTAL": str(total), "FAKE_FAIL": fail}
        return subprocess.run([str(USAGE)], capture_output=True, text=True, env=env)


def main() -> None:
    r = usage(1001)
    assert r.returncode == 0, r.stderr
    projects = json.loads(r.stdout)
    assert len(projects) == 1001 and projects[1000] == {"key": "k1000", "name": "K1000", "ncloc": "10"}, projects[1000]
    assert json.loads(usage(0).stdout) == []
    assert usage(1001, fail="2").returncode != 0, "a failed page fails the script, never a partial list"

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

    with tempfile.TemporaryDirectory() as tmp:
        key = Path(tmp, "key.agekey")
        subprocess.run(["age-keygen", "-o", str(key)], check=True, capture_output=True)
        recipient = subprocess.run(["age-keygen", "-y", str(key)], check=True, capture_output=True, text=True).stdout.strip()
        secrets = {"alm_secrets": {"GitHub": {"client_secret": "s", "private_key": "k"}}}
        Path(tmp, "plain.json").write_text(json.dumps(secrets))
        encrypted = subprocess.run(["sops", "encrypt", "--age", recipient, str(Path(tmp, "plain.json"))], check=True, capture_output=True, text=True).stdout
        assert "ENC[" in encrypted and '"k"' not in encrypted
        Path(tmp, "secrets.enc.json").write_text(encrypted)
        decrypt = ["bash", "-c", f'source "{BIN}/functions.sh" && decrypt_secrets "$1"', "_", tmp]
        subprocess.run(decrypt, check=True, env=os.environ | {"SOPS_AGE_KEY_FILE": str(key)})
        assert json.loads(Path(tmp, "secrets.auto.tfvars.json").read_text()) == secrets
        Path(tmp, "secrets.enc.json").unlink()
        Path(tmp, "secrets.auto.tfvars.json").unlink()
        subprocess.run(decrypt, check=True)
        assert not Path(tmp, "secrets.auto.tfvars.json").exists(), "no encrypted file, nothing written"


if __name__ == "__main__":
    main()
