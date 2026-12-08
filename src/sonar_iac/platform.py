"""Read the platform data of an environment: environments/base.tfvars.json with the environment's own
terraform.auto.tfvars.json over it, merged as the roots do (locals in environments/<env>/base.tf)."""

import json
from pathlib import Path

from sonar_iac.common import Json

ENV_DIR = "environments/main"
BASE_FILE = "base.tfvars.json"  # in environments/, next to the roots
ENV_FILE = "terraform.auto.tfvars.json"
KEY_PATTERN = "^[A-Za-z0-9_.:-]+$"  # SonarQube's own key rule; the roots' default project_key_pattern
MAPS = {"permission_sets", "standard_groups", "settings", "multi_settings", "field_settings", "alm"}


def read(path: Path) -> Json:
    return json.loads(path.read_text()) if path.exists() else {}


def overlay(base: Json, env: Json) -> Json:
    """Maps merge by key (env wins, null removes the key); any other variable: env's value when set."""
    out = dict(base)
    for k, v in env.items():
        if k in MAPS:
            out[k] = {kk: vv for kk, vv in (base.get(k, {}) | (v or {})).items() if vv is not None}
        elif v is not None:
            out[k] = v
    return out


def load_platform(env_dir: Path) -> Json:
    """The environment's variables after the merge; {} with neither file."""
    return overlay(read(env_dir.parent / BASE_FILE), read(env_dir / ENV_FILE))


def environments(root: Path) -> list[str]:
    """The environments CI applies: every root but the sample `example` (its state is local, for tests)."""
    return sorted(f.parent.name for f in (root / "environments").glob("*/main.tf") if f.parent.name != "example")
