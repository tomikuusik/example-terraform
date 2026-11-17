"""Prepare the LOCAL demo SonarQube: wait until it is UP, replace the default admin
password, create an admin token and write SONAR_HOST / SONAR_TOKEN to .env.

Idempotent: if .env already holds a working token, nothing changes.
Local demo only - never point this at a shared instance.
"""

import argparse
import secrets
import sys
import time
from pathlib import Path

import requests

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "host": "http://localhost:9000",  # overridden by SONAR_HOST in .env
    "env_file": ".env",
    "timeout_s": 300,
    "token_name": "opentofu-demo",
    "default_password": "admin",  # SonarQube's factory default
}


def read_env(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    pairs = (l.split("=", 1) for l in path.read_text().splitlines() if "=" in l and not l.startswith("#"))
    return {k.strip(): v.strip() for k, v in pairs}


def write_env(path: Path, values: dict[str, str]) -> None:
    path.write_text("".join(f"{k}={v}\n" for k, v in values.items()))
    path.chmod(0o600)


def wait_until_up(host: str, timeout_s: int) -> None:
    deadline = time.monotonic() + timeout_s
    status = "unreachable"
    while time.monotonic() < deadline:
        try:
            status = requests.get(f"{host}/api/system/status", timeout=5).json().get("status", "?")
            if status == "UP":
                return
        except requests.RequestException:
            pass
        print(f"  SonarQube status: {status} - waiting ...")
        time.sleep(5)
    sys.exit(f"SonarQube at {host} not UP after {timeout_s}s (last status: {status})")


def is_valid(host: str, auth: tuple[str, str]) -> bool:
    r = requests.get(f"{host}/api/authentication/validate", auth=auth, timeout=10)
    return r.ok and r.json().get("valid", False)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env-file", default=CONFIG["env_file"], help="env file to read/write (default: %(default)s)")
    p.add_argument("--host", help="SonarQube URL (default: SONAR_HOST from env file, else %s)" % CONFIG["host"])
    p.add_argument("--timeout", type=int, default=CONFIG["timeout_s"], help="seconds to wait for UP (default: %(default)s)")
    p.add_argument("--token-name", default=CONFIG["token_name"], help="name of the user token (default: %(default)s)")
    args = p.parse_args()

    env_path = Path(args.env_file)
    env = read_env(env_path)
    host = (args.host or env.get("SONAR_HOST") or CONFIG["host"]).rstrip("/")
    env["SONAR_HOST"] = host

    print(f"Waiting for {host} ...")
    wait_until_up(host, args.timeout)

    if env.get("SONAR_TOKEN") and is_valid(host, (env["SONAR_TOKEN"], "")):
        print(f"Existing token in {env_path} is valid - nothing to do.")
        write_env(env_path, env)
        return

    password = env.get("SONAR_ADMIN_PASSWORD") or ""
    if not password or password == "replace-me":
        password = secrets.token_urlsafe(18) + "aA1!"  # satisfies SonarQube's password policy

    # Plain requests, no Session: SonarQube answers basic auth with a session cookie, and a
    # cookie-authenticated POST without an XSRF header is rejected with 401.
    admin = ("admin", password)
    default = ("admin", CONFIG["default_password"])
    if is_valid(host, default):
        r = requests.post(
            f"{host}/api/users/change_password",
            auth=default,
            data={"login": "admin", "previousPassword": CONFIG["default_password"], "password": password},
            timeout=10,
        )
        r.raise_for_status()
        env["SONAR_ADMIN_PASSWORD"] = password
        write_env(env_path, env)  # persist at once so a later failure can't lose it
        print(f"Changed the default admin password (stored in {env_path} as SONAR_ADMIN_PASSWORD).")
    if not is_valid(host, admin):
        sys.exit("Cannot log in as admin with the default or the stored password. Reset with `mise run clean`.")

    # Token names are unique per user: revoke a stale one with the same name first.
    requests.post(f"{host}/api/user_tokens/revoke", auth=admin, data={"name": args.token_name}, timeout=10)
    r = requests.post(f"{host}/api/user_tokens/generate", auth=admin, data={"name": args.token_name}, timeout=10)
    r.raise_for_status()

    env["SONAR_ADMIN_PASSWORD"] = password
    env["SONAR_TOKEN"] = r.json()["token"]
    write_env(env_path, env)
    print(f"Created token '{args.token_name}' and wrote SONAR_HOST/SONAR_TOKEN to {env_path} (values not shown).")


if __name__ == "__main__":
    main()
