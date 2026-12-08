"""The configuration of the tools: every path and default in one typed object.

Precedence, highest first: a command's own flag, an environment variable SONAR_IAC_<KEY>, the file
(<root>/sonar-iac.toml, or --config / SONAR_IAC_CONFIG), the defaults below. Paths are relative to the repository
root (--root / SONAR_IAC_ROOT, default: the current directory).

`build` is the one loader: it makes any dataclass from a mapping and names the key and the file of a value it
refuses. The bootstrap loads its settings (bootstrap.yaml) with it.
"""

import dataclasses
import os
import re
import tomllib
import types
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar, Union, get_args, get_origin, get_type_hints

T = TypeVar("T")
FILE = "sonar-iac.toml"
ENV_PREFIX = "SONAR_IAC_"


ENVIRONMENT = r"[A-Za-z0-9_-]+"  # a folder of environments/: letters, digits, _ and -


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    # keys of sonar-iac.toml
    data_dir: Path = Path("data")  # the data files: quality_gates/, quality_profiles/, applications/, portfolios/, projects/<team>/
    environments_dir: Path = Path("environments")  # one root module per SonarQube instance, and base.tfvars.json
    modules_dir: Path = Path("modules")  # the OpenTofu modules the data files call
    main_environment: str = "main"  # its bootstrap generates data/; its platform data feeds the issue form; the default of every [ENV]
    sample_environments: list[str] = field(default_factory=lambda: ["example"])  # roots CI never applies
    reports_dir: Path = Path(".reports")  # local output of the tools and bin/tofu-plan (git-ignored)
    issue_form: Path = Path(".github/ISSUE_TEMPLATE/sonarqube-project.yml")  # generated
    stale_after_days: int = 180  # candidates: a project without analysis for longer is stale
    issue_env_var: str = "ISSUE_JSON"  # issue: the variable holding a request as JSON (field id => value); it wins over the body
    issue_body_env_var: str = "ISSUE_BODY"  # issue, approve-cleanup: the variable holding the issue's body as GitHub sends it
    bootstrap_dir: Path = Path(".bootstrap")  # the bootstrap's raw data, derived data and reports, per environment (git-ignored)
    bootstrap_settings: Path = Path("bootstrap/bootstrap.yaml")
    # not a key: where the paths above start
    root: Path = Path(".")

    @property
    def data(self) -> Path:
        return self.root / self.data_dir

    @property
    def projects(self) -> Path:
        """The team folders."""
        return self.data / "projects"

    @property
    def modules(self) -> Path:
        return self.root / self.modules_dir

    @property
    def environments(self) -> Path:
        return self.root / self.environments_dir

    @property
    def base_file(self) -> Path:
        """The platform data every environment starts from."""
        return self.environments / "base.tfvars.json"

    def environment(self, name: str) -> Path:
        """An environment's root module."""
        return self.environments / name

    def environment_name(self, name: str | None) -> str:
        """The environment a command works on: name, or the main one. ConfigError if it has no root module."""
        name = name or self.main_environment
        if not re.fullmatch(ENVIRONMENT, name) or not self.environment(name).is_dir():
            known = sorted(d.name for d in self.environments.glob("*/") if d.is_dir())
            raise ConfigError(f"not an environment: {self.environments_dir.as_posix()}/{name} - one of: {' '.join(known)}")
        return name

    @property
    def main(self) -> Path:
        return self.environment(self.main_environment)

    @property
    def reports(self) -> Path:
        return self.root / self.reports_dir

    @property
    def issue_form_file(self) -> Path:
        return self.root / self.issue_form

    @property
    def bootstrap(self) -> Path:
        return self.root / self.bootstrap_dir

    @property
    def bootstrap_settings_file(self) -> Path:
        return self.root / self.bootstrap_settings


def convert(value: Any, hint: Any, where: str) -> Any:
    """value as the type a dataclass field declares; ConfigError names `where` (the key and its file)."""
    origin = get_origin(hint)
    if origin in (Union, types.UnionType):
        options = [a for a in get_args(hint) if a is not type(None)]
        return None if value is None else convert(value, options[0], where)
    if dataclasses.is_dataclass(hint) and isinstance(hint, type):
        if not isinstance(value, Mapping):
            raise ConfigError(f"{where} must be a table, got {value!r}")
        return build(hint, value, where)
    if origin is list:
        if not isinstance(value, list):
            raise ConfigError(f"{where} must be a list, got {value!r}")
        return [convert(v, get_args(hint)[0], f"{where}[{i}]") for i, v in enumerate(value)]
    if origin is dict:
        if not isinstance(value, Mapping):
            raise ConfigError(f"{where} must be a table, got {value!r}")
        return {str(k): convert(v, get_args(hint)[1], f"{where}.{k}") for k, v in value.items()}
    if hint is Path:
        if not isinstance(value, (str, Path)) or not str(value):
            raise ConfigError(f"{where} must be a path, got {value!r}")
        return Path(value)
    if hint is bool or hint is int or hint is str:
        if type(value) is not hint:  # bool is an int: compare the exact type
            name = {bool: "true or false", int: "an integer", str: "a string"}[hint]
            raise ConfigError(f"{where} must be {name}, got {value!r}")
        return value
    return value  # Any


def build(cls: type[T], values: Mapping[str, Any], source: str, ignore: tuple[str, ...] = ()) -> T:
    """cls from a mapping of its fields; a key cls does not have (ignore aside) or a value of the wrong type is a
    ConfigError that names the key and the source."""
    hints = get_type_hints(cls)
    known = {f.name for f in dataclasses.fields(cls) if f.init}  # type: ignore[arg-type]
    if unknown := sorted(set(values) - known - set(ignore)):
        raise ConfigError(f"{source}: unknown key {', '.join(unknown)} (known: {', '.join(sorted(known))})")
    # a key without a value (YAML `key:`) keeps its default
    return cls(**{k: convert(v, hints[k], f"{source}: {k}") for k, v in values.items() if k in known and v is not None})


def from_text(text: str, hint: Any, where: str) -> Any:
    """An environment variable's text as the field's type: lists split on commas and spaces."""
    if hint is bool:
        if text.lower() not in ("1", "true", "yes", "0", "false", "no"):
            raise ConfigError(f"{where} must be true or false, got {text!r}")
        return text.lower() in ("1", "true", "yes")
    if hint is int:
        if not text.lstrip("-").isdigit():
            raise ConfigError(f"{where} must be an integer, got {text!r}")
        return int(text)
    if get_origin(hint) is list:
        return text.replace(",", " ").split()
    return text


def load(root: str | Path | None = None, file: str | Path | None = None, environ: Mapping[str, str] | None = None) -> Config:
    """The configuration of the repository at root: defaults, the file over them, SONAR_IAC_<KEY> over both.
    A file named explicitly must exist; <root>/sonar-iac.toml may be missing."""
    env = os.environ if environ is None else environ
    root = Path(root or env.get(f"{ENV_PREFIX}ROOT") or ".")
    named = file or env.get(f"{ENV_PREFIX}CONFIG")
    path = Path(named) if named else root / FILE
    values: dict[str, Any] = {}
    if named or path.exists():
        try:
            values = tomllib.loads(path.read_text())
        except OSError as e:
            raise ConfigError(f"{path}: {e.strerror}") from None
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"{path}: {e}") from None
    if "root" in values:
        raise ConfigError(f"{path}: unknown key root (the root is --root or {ENV_PREFIX}ROOT)")
    hints = get_type_hints(Config)
    overrides = {f.name: convert(from_text(env[var], hints[f.name], var), hints[f.name], var) for f in dataclasses.fields(Config)
                 if f.name != "root" and (var := ENV_PREFIX + f.name.upper()) in env}
    return dataclasses.replace(build(Config, values, str(path)), root=root, **overrides)
