"""Read the platform data of an environment: its terraform.auto.tfvars.json, the variables of its root."""

import json
from pathlib import Path

from sonar_iac.common import Json
from sonar_iac.config import Config

ENV_FILE = "terraform.auto.tfvars.json"
UNMANAGED = "unmanaged.auto.tfvars.json"
RULES_FILE = "unmanaged_rules.tf"
KEY_PATTERN = "^[A-Za-z0-9_.:-]+$"


def read(path: Path) -> Json:
    return json.loads(path.read_text()) if path.exists() else {}


def load_platform(cfg: Config, env: str) -> Json:
    """The environment's variables; {} without the file."""
    own = read(cfg.environment(env) / ENV_FILE)
    if "unmanaged_rules" in own:
        raise SystemExit(f"{cfg.environment(env) / ENV_FILE}: unmanaged_rules moved to {cfg.environment(env) / RULES_FILE}; set it there and remove the key")
    return own


def environments(cfg: Config) -> list[str]:
    """The environments CI applies: every root (environments/*/terraform.tf, as `environments` in
    bin/tofu-functions.sh) but the samples (`example`: its state is local, for tests); bin/environments lists the same."""
    return sorted(f.parent.name for f in cfg.environments.glob("*/terraform.tf") if f.parent.name not in cfg.sample_environments)
