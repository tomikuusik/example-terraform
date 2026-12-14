import json
from pathlib import Path

from sonar_iac.config import Config
from sonar_iac.platform import load_platform


def test_load_platform_reads_only_the_environments_own_file(repo: Path) -> None:
    (repo / "environments/prod/terraform.auto.tfvars.json").write_text(json.dumps({"settings": {"a": "1"}}))
    cfg = Config(root=repo)
    assert load_platform(cfg, "prod") == {"settings": {"a": "1"}}
    assert load_platform(cfg, "test") == {}, "no file: nothing, and nothing of another environment"
