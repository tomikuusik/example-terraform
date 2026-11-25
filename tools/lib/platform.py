"""Read the platform data: the variables environments/main sets in its terraform.auto.tfvars.json."""

import json
from pathlib import Path

from tools.lib.common import Json

PLATFORM_FILE = "environments/main/terraform.auto.tfvars.json"


def load_platform(path: Path) -> Json:
    """The variables the file sets; {} without it (before the bootstrap writes it)."""
    return json.loads(path.read_text()) if path.exists() else {}
