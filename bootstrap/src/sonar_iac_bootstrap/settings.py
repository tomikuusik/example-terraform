"""The bootstrap's settings (bootstrap/bootstrap.yaml) as one typed object, loaded like the tools' configuration
(sonar_iac.config.build): a key the file does not set keeps the default here, an unknown key or a value of the wrong
type is an error that names the key and the file."""

from dataclasses import dataclass, field
from pathlib import Path

from sonar_iac.common import load_yaml
from sonar_iac.config import Config, ConfigError, build


@dataclass(frozen=True)
class Match:
    """Which SonarQube project belongs to which repository (transform-match)."""
    ignore_case: bool = True
    key_patterns: list[str] = field(default_factory=lambda: [
        r"^(?P<org>[^:]+):(?P<repo>[^:]+)$",
        r"^[A-Za-z0-9]+[:_](?P<repo>.+)$",
        r"^(?P<repo>.+)$",
    ])


@dataclass(frozen=True)
class GitHub:
    host: str = "github.com"
    orgs: list[str] = field(default_factory=list)
    properties: dict[str, str] = field(default_factory=lambda: {"sof_code": "sof_code", "service_id": "service_id"})
    match: Match = field(default_factory=Match)


@dataclass(frozen=True)
class Settings:
    source_environment: str | None = None
    github: GitHub = field(default_factory=GitHub)
    cleanup_after_days: int = 180
    project_key_pattern: str = r"^[A-Za-z0-9_.:-]+$"
    permission_set_names: dict[str, list[str]] = field(default_factory=lambda: {
        "admin": ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"],
        "developer": ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"],
        "reader": ["codeviewer", "user"],
        "scanner": ["codeviewer", "scan", "user"],
    })
    ignore_groups: list[str] = field(default_factory=lambda: ["Anyone"])
    standard_tags: list[str] = field(default_factory=list)
    factor_team_defaults: bool = True
    min_projects_for_team_defaults: int = 2
    manage_alm: bool = False
    manage_profile_rules: bool = True
    add_matched_bindings: bool = False
    matched_binding_alm: str | None = None
    follow_standard_permissions: bool = False
    skip_settings: list[str] = field(default_factory=lambda: ["sonar.core.id", "sonar.core.startTime"])


def load_settings(path: Path | None) -> Settings:
    """The settings file over the defaults; the defaults alone without a path. A path must exist."""
    if path is None:
        return Settings()
    if not path.exists():
        raise ConfigError(f"{path}: no such settings file")
    return build(Settings, load_yaml(path), str(path))


def settings_for(flag: str | None, cfg: Config) -> Settings:
    """What a part works with: the file its --settings names, else bootstrap_settings of the configuration if that
    file exists, else the defaults."""
    if flag:
        return load_settings(Path(flag))
    return load_settings(cfg.bootstrap_settings_file if cfg.bootstrap_settings_file.exists() else None)


def source(cfg: Config, flag: str | None) -> str:
    """The environment whose bootstrap reads GitHub and writes data/: source_environment of the settings, else the
    main environment of the configuration. ConfigError if it has no root module."""
    return cfg.environment_name(settings_for(flag, cfg).source_environment)
