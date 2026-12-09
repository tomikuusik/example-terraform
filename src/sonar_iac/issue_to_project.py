"""Turn a parsed "SonarQube project request" issue into a change of the data files.

Reads the request from $ISSUE_BODY, the body of an issue opened from the form (as the `issues` event carries it), or
from $ISSUE_JSON, the same answers as JSON (field id => value), and by its action:
  create / update  data/projects/<team>/<KEY with ':' -> '_'>.tf, one module block; checked against the platform
                   data and the module names in data/ (issue_form.py collect); values the team's _team.tf
                   has are local.team references
  rename           sonar-iac rename: the file, applications / portfolios, a moved block
  move             to the team new_team (ProjectStore.move; a team s<N> sets the tag service-<N>), with a moved block in each environment that
                   calls both team folders; the note names environments that call only the old one
  delete           removes the file and the key from applications / portfolios, and writes a removed block into
                   the team folder's moved.tf: the plan forgets the project, which stays in SonarQube
  team             a new folder data/projects/<team_name>/ whose _team.tf holds the request's values (an s<N> team
                   also the tag service-<N>); its projects use them as local.team (`key` output: the team)
Each action is one handler in issue_actions.py. Issue content is treated as data only: it reaches HCL only as
escaped strings, never as an expression. Then the folders' generated files (sonar-iac folders).

  ISSUE_JSON='{"action":"create","team":"team_x","key":"my-org:my-repo","name":"My Repo"}' \\
    uv run sonar-iac issue [--pull-request DIR]
"""

import argparse
import json
import os
import sys
from pathlib import Path

import yaml

from sonar_iac import pull_request
from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.issue_actions import ACTIONS, Context, Request, RequestError
from sonar_iac.issue_form import collect, parse_body
from sonar_iac.repository import Repository

__all__ = ["RequestError", "apply_request"]


def apply_request(issue: Json, repo: Repository) -> tuple[str, str, Path, str]:
    """Run the request's action. Returns (action, key, the file written or deleted, note): the moved file of a rename,
    the removed block of a delete, the dropped-comments note of an update, else ""."""
    request = Request(issue)
    if (name := request.answer("action")) not in ACTIONS:
        raise RequestError(f"action must be one of {', '.join(ACTIONS)}, got {name!r}")
    r = ACTIONS[name].run(request, Context(repo, collect(repo)))
    return r.action, r.key, r.path, r.note


def request(cfg: Config, json_var: str | None = None) -> Json:
    """The request to carry out: $ISSUE_JSON (field id => value) when set, else $ISSUE_BODY, the body of an issue
    opened from the form, read with the committed form. SystemExit when neither is set."""
    json_var, body_var = json_var or cfg.issue_env_var, cfg.issue_body_env_var
    if json_var in os.environ:
        issue = json.loads(os.environ[json_var])
        if not isinstance(issue, dict):
            raise RequestError(f"${json_var} must be a JSON object")
        return issue
    if body_var not in os.environ:
        sys.exit(f"neither {json_var} nor {body_var} is set")
    return parse_body(os.environ[body_var], yaml.safe_load(cfg.issue_form_file.read_text()))


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env-var", help="variable holding the request as JSON (default: issue_env_var of the configuration, ISSUE_JSON)")
    p.add_argument("--pull-request", metavar="DIR", help="write the pull request's title and body.md to this folder (bin/gh-pull-request)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    try:
        action, key, path, note = apply_request(request(cfg, args.env_var), Repository(cfg))
    except (json.JSONDecodeError, RequestError) as e:
        sys.exit(f"invalid request: {e}")
    print(("created team folder of" if action == "team" else f"{action}d") + f" {path}" + (f"\n{note}" if note else ""))
    if args.pull_request:
        pull_request.write(Path(args.pull_request), f"SonarQube: {action} {key}", f"Generated from the issue by `sonar-iac issue`.\n\n{note}")


COMMAND = Command("issue", "Apply a parsed issue form ($ISSUE_JSON) to the data files: create, update, rename, move, delete, team", arguments, run, __doc__)
