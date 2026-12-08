"""Turn a parsed "SonarQube project request" issue into a change of the data files.

Reads the JSON produced by stefanbuck/github-issue-parser from an environment variable
(default ISSUE_JSON) and, by its action:
  create / update  data/projects/<team>/<KEY with ':' -> '_'>.tf, one module block; checked against the platform
                   data and the module names in data/ (issue_form.py collect); values the team's _team.tf
                   has are local.team references
  rename           sonar-iac rename: the file, applications / portfolios, a moved block
  move             to the team new_team (ProjectStore.move; a team s<N> sets the tag service-<N>), with a moved block in each environment that
                   calls both team folders; the note names environments that call only the old one
  delete           removes the file and the key from applications / portfolios; the state must
                   forget the project before the apply (`note`, in the PR body) - it stays in SonarQube
  team             a new folder data/projects/<team_name>/ whose _team.tf holds the request's values (an s<N> team
                   also the tag service-<N>); its projects use them as local.team (`key` output: the team)
Each action is one handler in issue_actions.py. Issue content is treated as data only: it reaches HCL only as
escaped strings, never as an expression. Then the folders' generated files (sonar-iac folders).

  ISSUE_JSON='{"action":"create","team":"team_x","key":"my-org:my-repo","name":"My Repo"}' \\
    uv run sonar-iac issue
"""

import argparse
import json
import os
import sys
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.issue_actions import ACTIONS, Context, Request, RequestError
from sonar_iac.issue_form import collect
from sonar_iac.repository import Repository

__all__ = ["RequestError", "apply_request"]


def apply_request(issue: Json, repo: Repository) -> tuple[str, str, Path, str]:
    """Run the request's action. Returns (action, key, the file written or deleted, note): the moved file of a rename,
    the state command of a delete, the dropped-comments note of an update, else ""."""
    request = Request(issue)
    if (name := request.answer("action")) not in ACTIONS:
        raise RequestError(f"action must be one of {', '.join(ACTIONS)}, got {name!r}")
    r = ACTIONS[name].run(request, Context(repo, collect(repo)))
    return r.action, r.key, r.path, r.note


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env-var", help="variable holding the issue JSON (default: issue_env_var of the configuration, ISSUE_JSON)")
    p.add_argument("--github-output", help="append action=/key=/note= to this file (GitHub Actions $GITHUB_OUTPUT)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env_var = args.env_var or cfg.issue_env_var
    if env_var not in os.environ:
        sys.exit(f"environment variable {env_var} is not set")
    try:
        action, key, path, note = apply_request(json.loads(os.environ[env_var]), Repository(cfg))
    except (json.JSONDecodeError, RequestError) as e:
        sys.exit(f"invalid request: {e}")
    print(("created team folder of" if action == "team" else f"{action}d") + f" {path}" + (f"\n{note}" if note else ""))
    if args.github_output:
        with open(args.github_output, "a") as f:
            f.write(f"action={action}\nkey={key}\nnote={note}\n")


COMMAND = Command("issue", "Apply a parsed issue form ($ISSUE_JSON) to the data files: create, update, rename, move, delete, team", arguments, run, __doc__)
