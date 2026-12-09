"""Where the bootstrap keeps its local data: one folder per environment, .bootstrap/<env>/ (bootstrap_dir of the
configuration, git-ignored). Each environment is its own SonarQube instance, so nothing in it is shared."""

from dataclasses import dataclass
from pathlib import Path

from sonar_iac.config import Config


@dataclass(frozen=True)
class Workspace:
    dir: Path

    @classmethod
    def of(cls, cfg: Config, env: str | None = None) -> "Workspace":
        """The workspace of an environment; without one, of the main environment, whose bootstrap generates data/."""
        return cls(cfg.bootstrap / (env or cfg.main_environment))

    @property
    def snapshot(self) -> Path:
        """Raw SonarQube data, one JSON file per area (fetch-sonarqube)."""
        return self.dir / "raw/sonarqube"

    @property
    def github(self) -> Path:
        """Raw repository custom properties, <org>.json (fetch-github)."""
        return self.dir / "raw/github"

    @property
    def github_repos(self) -> Path:
        """Raw repository lists, <org>.json (fetch-github)."""
        return self.dir / "raw/github_repos"

    @property
    def github_properties(self) -> Path:
        """<org>:<repo> => {sof_code, service_id} (transform-properties)."""
        return self.dir / "derived/github_properties.json"

    @property
    def project_properties(self) -> Path:
        """Project key => what the GitHub match found (transform-match)."""
        return self.dir / "derived/project_properties.json"

    @property
    def model(self) -> Path:
        """What generate-config wrote the data files from; generate-imports computes the addresses from it."""
        return self.dir / "derived/model.json"

    @property
    def written(self) -> Path:
        """{"platform": bool, "paths": [model paths]}: what the last generate-config run wrote, so what generate-imports covers."""
        return self.dir / "derived/written.json"

    @property
    def starter_base(self) -> Path:
        """The platform data as it was before the first generate-config: what `reset` puts back."""
        return self.dir / "starter/base.tfvars.json"

    @property
    def starter_host(self) -> Path:
        """The main environment's own file as it was before the first generate-config (it holds the instance's host)."""
        return self.dir / "starter/main.auto.tfvars.json"

    @property
    def reports(self) -> Path:
        return self.dir / "reports"
