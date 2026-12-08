"""What a subcommand of `sonar-iac` or `sonar-iac-bootstrap` is, and the parser that runs one."""

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Command:
    name: str
    summary: str  # one line, for the command list
    arguments: Callable[[argparse.ArgumentParser], object]
    run: Callable[[argparse.Namespace], None]
    doc: str | None = None  # the module's docstring: `<command> --help`


def parser(prog: str, description: str, commands: Sequence[Command]) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=prog, description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", metavar="<command>", required=True)
    for c in commands:
        s = sub.add_parser(c.name, help=c.summary, description=c.doc or c.summary, formatter_class=argparse.RawDescriptionHelpFormatter)
        c.arguments(s)
        s.set_defaults(run=c.run)
    return p


def dispatch(prog: str, description: str, commands: Sequence[Command], argv: Sequence[str] | None) -> None:
    """Parse argv (None: the process's) and run its command."""
    args = parser(prog, description, commands).parse_args(argv)
    args.run(args)
