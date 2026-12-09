"""What a subcommand of `sonar-iac` or `sonar-iac-bootstrap` is, and the parser that runs one."""

import argparse
import csv
import json
import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import yaml

from sonar_iac.config import FILE, Config, ConfigError, load


@dataclass(frozen=True)
class Command:
    name: str
    summary: str
    arguments: Callable[[argparse.ArgumentParser], object]
    run: Callable[[argparse.Namespace, Config], None]
    doc: str | None = None


def parser(prog: str, description: str, commands: Sequence[Command]) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=prog, description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", dest="repository_root", help="repository root (default: $SONAR_IAC_ROOT, else the current directory)")
    p.add_argument("--config", dest="config_file", help=f"configuration file (default: $SONAR_IAC_CONFIG, else <root>/{FILE} if it exists)")
    sub = p.add_subparsers(dest="command", metavar="<command>", required=True)
    for c in commands:
        s = sub.add_parser(c.name, help=c.summary, description=c.doc or c.summary, formatter_class=argparse.RawDescriptionHelpFormatter)
        c.arguments(s)
        s.set_defaults(run=c.run)
    return p


def dispatch(prog: str, description: str, commands: Sequence[Command], argv: Sequence[str] | None) -> None:
    """Parse argv (None: the process's), load the configuration and run the command with it. Bad input (a missing or
    unreadable file, invalid JSON, CSV, YAML or regex, a configuration error) exits with one line."""
    args = parser(prog, description, commands).parse_args(argv)
    try:
        args.run(args, load(args.repository_root, args.config_file))
    except ConfigError as e:
        sys.exit(f"configuration: {e}")
    except OSError as e:
        sys.exit(f"{e.filename}: {e.strerror}" if e.filename else str(e))
    except (json.JSONDecodeError, csv.Error, re.error, yaml.YAMLError) as e:
        sys.exit(f"invalid input: {e}")
