"""Read the platform data of an environment: environments/base.tfvars.json with the environment's own
terraform.auto.tfvars.json over it, merged as the roots do (locals in environments/<env>/base.tf)."""

import json
from pathlib import Path

from sonar_iac.common import Json
from sonar_iac.config import Config

ENV_FILE = "terraform.auto.tfvars.json"
UNMANAGED = "unmanaged.auto.tfvars.json"
RULES_FILE = "unmanaged_rules.tf"
KEY_PATTERN = "^[A-Za-z0-9_.:-]+$"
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


def load_platform(cfg: Config, env: str) -> Json:
    """The environment's variables after the merge; {} with neither file."""
    own = read(cfg.environment(env) / ENV_FILE)
    if "unmanaged_rules" in own:
        raise SystemExit(f"{cfg.environment(env) / ENV_FILE}: unmanaged_rules moved to {cfg.environment(env) / RULES_FILE}; set it there and remove the key")
    return overlay(read(cfg.base_file), own)


def environments(cfg: Config) -> list[str]:
    """The environments CI applies: every root (environments/*/terraform.tf, as `environments` in
    bin/tofu-functions.sh) but the samples (`example`: its state is local, for tests); bin/environments lists the same."""
    return sorted(f.parent.name for f in cfg.environments.glob("*/terraform.tf") if f.parent.name not in cfg.sample_environments)
