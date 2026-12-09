# Run OpenTofu: CI, Docker and plan review

CI plans every environment on a pull request and applies the reviewed plan on `main`. The same `bin/` scripts run on a machine and in Docker.

## Run OpenTofu in CI

CI builds one image from the `Dockerfile` with buildah and runs every step in it through a `bin/` script
(`bin/in-image <script>`). It installs nothing else: no mise, and only GitHub's own actions (`actions/checkout`,
`actions/upload-artifact`, `actions/download-artifact`, each pinned to a commit). Every workflow has the least
`permissions` it needs, and issue text reaches a script only through `env:`.

| Action | Commit | Version |
|---|---|---|
| `actions/checkout` | `3d3c42e5aac5ba805825da76410c181273ba90b1` | v7.0.1 |
| `actions/upload-artifact` | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` | v7.0.2 |
| `actions/download-artifact` | `9000827ccba6bdab643e8b6fd33ac0654aef8333` | v8.0.2 |

To update an action, change its commit in every workflow and here (`tests/test_layout.py` compares them).

| Workflow | Runs on | Does |
|---|---|---|
| `checks.yml` (reusable) | Called by `ci.yml`: every pull request, every push to `main` | `bin/check` (generated files, ruff, mypy, shellcheck, actionlint, hadolint, `tofu fmt` / `validate` / `test`) and `bin/test` (pytest). No secret: it runs for a fork's pull request too. |
| `ci.yml` | Pull request, push to `main`, manual run (`environment` input: `all`, `test` or `main`) | Job `checks` (`checks.yml`), then `environment.yml` for `test`, then for `main` (`needs`: a failed `test` stops `main`; nothing applies before `checks` pass), with `secrets: inherit`: the called jobs name a GitHub Environment, whose secrets are the ones they read. Concurrency: an `apply` job holds the group `apply-<env>` and is never cancelled; a `plan` job holds `plan-<env>-<ref>` and a newer run of the same ref cancels it, so a pull request's plan cannot cancel a pending apply; `bin/tofu-plan` and `bin/tofu-apply` wait up to 10 minutes for the state lock (`-lock-timeout=10m`). The environments are fixed in `ci.yml` and in the input's options; a new one needs a job and an option there (a test fails until it has them). The environment jobs are skipped for a fork's pull request, which gets no secret. |
| `environment.yml` (reusable) | Called by `ci.yml` | Job `plan`, in the GitHub Environment `<env>-plan`: `bin/tofu-check <env>`, `bin/tofu-plan <env>`; the job summary shows a table of changes per resource type and every delete, replace and forget, the job log the full plan. On a push to `main` it seals the plan (`bin/plan-file seal`) and uploads it (kept 30 days, GitHub's longest approval wait); job `apply`, in the GitHub Environment `<env>`, downloads it, opens it and runs `bin/tofu-apply <env>`: it applies exactly the plan the `plan` job made and a reviewer read, or fails if the state changed since. |
| `issue-to-pr.yml` | The label `approved-request` on an issue | `bin/issue-request` (the issue's body through `ISSUE_BODY`), `bin/check`, then `bin/gh-pull-request` on the runner: commit, push, open the pull request with `gh`. |
| `cleanup-scan.yml` | Weekly, manual run (`dry_run`) | `bin/gh-cleanup-issues list`, `bin/cleanup-scan` in the image, `bin/gh-cleanup-issues sync`; `GH_TOKEN` is set for the job, for the `bin/gh-*` steps on the runner (`bin/in-image` does not pass it on) ([Find what could be deleted](cleanup.md#find-what-could-be-deleted)). |
| `cleanup-to-pr.yml` | The label `approved-cleanup` on a `cleanup-candidate` issue | `bin/cleanup-request`, `bin/check`, `bin/gh-pull-request`. |

A plan holds the variables, secrets included, and a workflow artifact can be downloaded by everyone who can read the
repository. So only the sealed plan is uploaded: AES-256 with the key `PLAN_KEY`, or the environment's `SONAR_TOKEN`
when there is none, with the plan's SHA-256 inside. Both jobs must have the same one, or the apply stops: the
checksum catches a wrong key that decrypts without an error.

The `bin/tofu-*` scripts are the same in CI, Docker and mise ([Scripts](../reference/scripts.md#scripts)). Each takes exactly one
environment and stops before OpenTofu runs when an argument, an environment variable or a secret is missing,
naming each one and never a value.

### Run CI's steps on a machine

`bin/in-image` builds the same image and runs a step in it, with the repository mounted: buildah and podman as in
CI, else podman alone, else docker. Only the variables the scripts read enter the container, by name. Docker runs
it with your user and group id, so the files it writes are yours; rootless podman maps the container's root to you.
`IMAGE=<name>` runs that image and builds nothing.

```bash
bin/in-image bin/check                      # what checks.yml runs
bin/in-image bin/test -k rename
bin/in-image bin/tofu-plan test             # needs SONAR_TOKEN (or SONAR_TOKEN_TEST) and the backend's token
ISSUE_BODY="$(cat issue.md)" ISSUE_NUMBER=7 bin/in-image bin/issue-request
```

`mise run ci -- <step>` is the same. With the tools of `mise.toml` installed, run a script directly:
`mise run check`, `mise run tools:test`, `mise run tofu:plan -- test`. `bin/gh-pull-request` and
`bin/gh-cleanup-issues` talk to GitHub with `gh` and are not for a machine.

### Set up once

Per environment (`main`, `test`):

1. In `environments/<env>/terraform.tf`, replace the placeholders of `backend "remote"`: `hostname` (your
   Artifactory host), `organization` (its Terraform backend repository), the workspace `name`.
2. Create the GitHub Environment `<env>-plan` with the secrets
   `SONAR_TOKEN`, `ARTIFACTORY_TOKEN` and, if the data needs them, `SECURED_SETTINGS` and `ALM_SECRETS`
   (the JSON of `TF_VAR_secured_settings`, `TF_VAR_alm_secrets`), or `SOPS_AGE_KEY` for a committed
   `secrets.enc.json` ([Keep secrets encrypted in the repository](secrets.md#keep-secrets-encrypted-in-the-repository)).
   Every plan runs in it: of a pull request, a manual run and a push to `main`. A pull request runs its own code
   (`bin/tofu-plan`, any `.tf`) with these secrets, so either give `<env>-plan` *Required reviewers* (a maintainer
   reads the diff, then approves the run; a push to `main` then waits for the same approval before it plans), or
   accept that everyone who can push a branch can read them.
3. Create the GitHub Environment `<env>` with `SONAR_TOKEN` and `ARTIFACTORY_TOKEN` (the same token as in
   `<env>-plan`, or a `PLAN_KEY` in both). The apply runs in it: give it *Required reviewers*, who read the plan in
   the `plan` job's summary and then approve, and limit it to the branch `main` (*Deployment branches*).
4. In `.github/workflows/environment.yml` and `.env.example`, rename `TF_TOKEN_artifactory_example_com` to `TF_TOKEN_`
   plus your host, with `.` replaced by `_` and `-` by `__`. `bin/tofu-check` names the variable it expects;
   `bin/in-image` passes every `TF_TOKEN_*` into the container.

Once per repository: a pull request opened with the workflow's own `GITHUB_TOKEN` starts no workflow, so CI
would not plan the pull requests of `issue-to-pr` and `cleanup-to-pr`. Give them the repository secret
`PR_TOKEN`: a GitHub App installation token or a fine-grained token with *Contents* and *Pull requests* write
on this repository. Without it, close and reopen such a pull request to start its plan. `cleanup-scan` needs the
repository variable `SONAR_HOST` and the secret `SONAR_READ_TOKEN`.

After the first apply after a bootstrap, delete `environments/<env>/imports.tf` in a pull request.

## Run OpenTofu in Docker

The `Dockerfile` is CI's toolchain: OpenTofu, SOPS, age, `jq`, uv with Python and the locked dependencies, and the
linters (shellcheck, actionlint, hadolint), for linux/amd64. `mise.toml` pins the same tools for work on a machine;
a test (`tests/test_versions.py`) fails when a version differs between the two files, and names the tool and both
values. The repository is mounted, so the image also works on Windows with Docker Desktop. Copy `.env.example` to `.env` (git-ignored) and fill it in.

```bash
docker build -t sonarqube-iac .
docker run --rm -v "${PWD}:/repo" --env-file .env sonarqube-iac bin/tofu-check main
docker run --rm -v "${PWD}:/repo" --env-file .env sonarqube-iac bin/tofu-plan main
docker run --rm -v "${PWD}:/repo" --env-file .env sonarqube-iac bin/tofu-apply main
```

Podman and buildah take the same commands (`buildah build -t sonarqube-iac .`, `podman run …`).
Without Docker: `mise run tofu:check -- main`, `mise run tofu:plan -- main`, `mise run tofu:apply -- main`.

## Review a plan

`mise run plan:csv` turns `environments/main/plan.json` into `.reports/main/plan.csv`, one row per resource, for a
spreadsheet; `mise run plan:csv -- <env>` does the same for `environments/<env>`. For the columns, see [Tools reference](../reference/tools.md#plancsv). The repository has no graphical
view: `tofu graph -type=plan` draws the dependency graph, which is unreadable at thousands of resources.
