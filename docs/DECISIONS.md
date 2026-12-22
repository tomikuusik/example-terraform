# Decisions

Decisions agents made without asking, and owner decisions marked "owner", newest first. Each names its item (`git log --grep SQ-n`).

## 2026-12-23: the bootstrap is a project of its own, and four items closed (SQ-115, SQ-118, owner)

| Decision | Why |
|---|---|
| `bootstrap/` has its own `pyproject.toml`, `uv.lock` and `.python-version`. | To delete it is to delete the folder, its task and what the docs say about it. The price is a second lock file. Rejected: a uv workspace, whose one lock file and test paths name the bootstrap. |
| ruff also selects `B`, `E` and `UP`, without `E501`. | 35 lines are longer than 160, mostly tables of test cases. |
| Owner, closed without a change: SQ-53 (a new profile that inherits from a new one), SQ-192 (a rule taken out of `deactivate`). | `README.md` names both, with what to do. |
| Owner, closed without a change: SQ-163 (an offline test of the `import` blocks), SQ-151 (automatic updates of the pinned versions). | A test of that size for blocks that rarely change. The versions are updated by hand. |

## 2026-12-22: a review against the reference of OpenTofu and the provider (SQ-218, owner)

Three agents compared the code with the documentation; each proposal below was tried before the owner chose.

| Decision | Why |
|---|---|
| A quality profile ignores a new name, and `prevent_destroy` is gone. | `destroy = false` turns a replacement into forget and create. Tried: a profile renamed in SonarQube was forgotten and a second one created. |
| `moved` for a changed project key and a renamed profile. | Tried with the root module on the testbed: the project keeps its settings, no rule is applied again. The grants of editors still need `state rm`: the provider reads them by the old name. |
| `enabled` in place of `count`. | OpenTofu's own form for an optional resource. It moves the state from `[0]` by itself, and forgets with `destroy = false`. |
| `teams/` compares the attributes; the variable `raw` of `teams/_schema` is gone. | A variable of type `any` must not be read into, says the reference. It also let TFLint's check for unused declarations come back. |
| CI pushes a state that the backend refused, with `-lock=false`, and never writes the lock file. | Tried against a fake of the `remote` backend: OpenTofu leaves `errored.tfstate`, which went with the job, and keeps the workspace locked, so a push that takes the lock fails (corrected by SQ-220). Without an entry in the lock file, it picked a version by itself. |
| Rejected: `reset` on a rule written as `{}`. | Tried: a rule that is off stays off. |
| Rejected: `moved` for a profile whose depth changes. | Tried: `Error: Cycle`. Without it, six changes of depth were right. |
| Rejected: a `check` that reads the active rules. | It finds a rule that was switched off, but no plan is empty any more. |
| Rejected: `data.sonarqube_project` for a misspelled key. | Tried: no error. |
| Owner, not now: a daily plan, plans without a lock, import IDs from data sources. | The last one would also adopt what only has the same name. |

## 2026-12-22: gates of a project folder, and no more guardrails (SQ-215 to SQ-217, owner)

| Decision | Why |
|---|---|
| Owner: a project folder builds its own gate with `sonarqube_qualitygate`, not through `modules/platform`. No check for it. | The module configures the whole instance: a project's `is_default` and `settings` changed it for everyone. The platform team reads the code of a folder anyway. A reference to the gate also gives OpenTofu the order, so `depends_on` goes. |
| Owner: a gate that leaves the data is deleted, as before. | Asked, with `destroy = false` as the other option. |
| Owner: no checks for values that cannot be meant, such as a coverage of `0.85`. | Asked: who reads the plan sees them. |

## 2026-12-22: words, defaults, like and exceptions (SQ-214, owner)

Four additions to the data, in place of code in a project folder: one webhook took 3 files and 44 lines, now 1 and 2.

| Decision | Why |
|---|---|
| Owner: a webhook or link that leaves a project file is deleted; access and the new code definition stay. | A deleted line must not lock a team out, and an old webhook must not go on sending. |
| Owner: a gate exception ends with the next apply. Rejected: a nightly apply. | It would also undo changes of the UI unseen. |
| After its day an exception names the own or the default gate. | A gate that is only taken away stays in SonarQube. |
| `admin` is not a permission of a project file. | A team owns its files: it could give itself the project, delete it or change its gate. |
| `like` is in a file of its own, one step deep. | So it works when the gates are written in HCL. A gate like a gate with a `like` would lose conditions, so it is refused. |
| The bootstrap writes `null` for a default of the team that a project does not have, and keeps webhooks, links, access and new code of a file. | Without it, the default would change a gate or make a private project public, and a new run would delete the webhooks. |
| `teams/main.tf` merges the defaults, not the loader in each team folder. | A copied loader of an older team would ignore the file without a word. |

## 2026-12-22: what protects a project (SQ-213, SQ-212, owner)

| Decision | Why |
|---|---|
| Owner: the lifecycle settings of `modules/project` are enough. Removed: a check in `scripts/apply` that refused a plan which deletes a project. | Less code of our own. What stays open: a team that builds a project without the module. The guide says not to. |
| A project needs `destroy = false` and `ignore_changes = [name]`, as in `modules/project`. Corrected by SQ-218: `prevent_destroy` has no effect next to `destroy = false`. | Tried: with `prevent_destroy` alone, the project was deleted when its folder was removed. With `destroy = false` it is only forgotten. |
| The settings of a project are not offered. | Taking one away resets every setting of the project. |

## 2026-12-22: lean fixes for the review findings (SQ-202, SQ-203, SQ-205 to SQ-210, owner)

Asked for: native OpenTofu features, little code, few tests of our own; close what has no simple fix.

| Decision | Why |
|---|---|
| SQ-205: `unknown_attributes` compares the names in the data with a list, in the plan of `platform/` and `teams/`. | It runs offline and in every plan. An attribute that a module gets and the list lacks is refused at once. One that a module loses must be taken off the list by hand. |
| SQ-205: a profile has `parent`, which must be in the data, or `built_in_parent`. | A misspelled parent was taken for a built-in one, and a parent that left the data took its rules away from its children: 21 to 1 in a review with a stub. Both names in the wrong place fail the plan. The names of built-in profiles differ per version, so the data says which it is. |
| Rejected for SQ-205: symbol libraries of OpenTofu 1.13, shared types between modules. | It would end the double type of a project, not find a typo. An experiment that "should not be relied upon in production": look again when it is stable. |
| Rejected: the warning "Object attribute is ignored" (since 1.11) and `convert`. | Tried: the warning needs a literal in HCL, not JSON; `convert` drops the name as silently. |
| Rejected: a JSON Schema for the editor. | It helps in the IDE only, CI would need one more tool, and it is a second copy of the types. |
| SQ-207: the values of an environment are in `locals.tf`, so `main.tf` is the same everywhere and one more name in the existing comparison covers it. | The file name of the HashiCorp style guide. No new test. |
| SQ-207: `teams/main.tf` calls `teams/_schema` for every team; before, each team folder did. | No team folder can skip the check, so nothing needs comparing. Found by a review. |
| SQ-206: the test of the root module compares with the locals, not with fixed values. | An edit of `locals.tf` that a guide describes must not fail it. Left: the keys of `github_secrets` in the test must match a new integration. |
| SQ-209 closed: the impacts and the priority of a rule are a limit in the README. | The provider cannot set them. Tried on the testbed: an apply removes the priority, so the bootstrap lists such rules; without a severity in the data it keeps the impacts. |
| SQ-210: one line for an HTTP error, and the file name for invalid JSON. | One handler in `cli.py` and one function that reads JSON. |

## 2026-12-22: small steps, test before prod, blocks for an older state (SQ-204, owner)

Asked for: generate each part on its own, bring it to test and then to prod, generate the `moved` and forget blocks, all
leaner than on the branch `refactor`.

| Decision | Why |
|---|---|
| Each kind is a command that takes names; `platform` and `all` are groups of them. `project KEY` became `projects [KEY...]`. | One grammar. Without names a file is replaced, with names it is added to. |
| `settings` takes no names. | Its file is one object: settings, secured keys and the new code definition. |
| An environment names the teams it manages (`managed` of `teams/`); `null` is every team. Rejected: the old `promote`, with team folders per environment, a catch-all of unmanaged projects and moved blocks. | One word in one file brings a team to prod. A project's address does not change, so nothing moves. |
| The filter is in `teams/`, not in the root modules. It holds back an application or portfolio that lists a project of another team. | One rule for every environment. A list of all teams gives the same as `null`. |
| An application and a portfolio are forgotten when they leave the data, no longer deleted. The visibility of a portfolio is set at creation only. | With `managed`, moving a listed project to another team deleted them in prod. The price: delete one in the UI. The provider replaces a portfolio to change its visibility, which fails while the old one is there. |
| Test before prod for later changes is the run by hand of CI, not a second job. | It exists. The owner's matrix stays. |
| `moves` is a filter, plan JSON in and HCL out. The old one had a rules file, markers in the target file, a report and import blocks. | The imports are there already (`imports.tf`), and a shell redirect writes the file. |
| `moves` forgets by default what has no partner and is not declared. The old one stopped, unless `--forget-unmatched`. | Forgetting never deletes. What stays a deletion is listed. |
| A project with settings of its own, a gate made with `copy_from` and an integration with other secrets are not moved but forgotten. | A move made the next apply reset every setting of the project, or replace the gate and the integration. Found by a review with the real provider and a fake API. |
| The rules of quality profiles are not moved. | On the testbed a moved rule was replaced, because the `terraform_data` beside it is new: 12 to destroy. Forgotten and applied again: 0. |

Tried on the testbed, 127 gates, 7 templates, 1 profile and 5 projects under other addresses, with a link and a gate that
the code does not have: 151 to destroy without the blocks; with them 0 to destroy, 15 forgotten, and after the apply no changes.

## 2026-12-22: the bootstrap reads GitHub again (SQ-201, owner)

This replaces one row of 2026-12-21 below: the match of projects to GitHub repositories went.

| Decision | Why |
|---|---|
| Owner: a small version of the old fetch, which keeps every custom property of a repository. Rejected: all of the old one (tags, suggested bindings, `_conflict`, the cleanup CSV), and none. | The match sorts projects into teams without hand work. |
| `teams/generated/github.json` holds every property of every repository read, as GitHub returns it, and the repository of each project. They are not an attribute of the project file. A later run drops only the entry of a project that is now bound elsewhere. | A value is a string, a list or null. The type of `teams/_schema` needs one type for all of them, and `modules/project` would need a variable that nothing uses. |
| A key counts only when the organization fits too. A repository of the same name elsewhere is a candidate in the file. | The old patterns gave `acme:billing` the repository `other/billing` and its team, without a warning. |
| A `service_id` that a folder name cannot hold is listed, not changed to fit. | The old rule put `4.2` and `4-2` into one folder. |
| `requests` with the read-only session, no `gh`. The property `service_id` is a constant, the organizations are an option. | One client refuses every write. No settings file for one value. |

## 2026-12-22: Dockerfile, tofu scripts and an example CI (SQ-199, SQ-200, owner)

This replaces two rows of 2026-12-21 below: no Dockerfile and workflows, and no `bin/tofu-*` wrappers.

| Decision | Why |
|---|---|
| Owner: a push to `main` applies the plan of the same job. | Chosen over plan only. No plan artifact is needed; the price is that the merge is the approval. |
| Owner: test and prod run in parallel, in one matrix, with `fail-fast: false`. Rejected: a reusable workflow called twice with `needs`. | "They can run in parallel because the data is different so keep matrix." Each has its own instance and state, but both load the same `platform/` and `teams/`: a mistake there reaches both at once. GitHub does not guarantee the order of matrix jobs, so a matrix cannot put test first. |
| Owner: the summary counts per resource type and lists every address. | Chosen over short lists. GitHub drops a step summary over 1 MiB, so the list stops at 1 MB and says how many it leaves out; destroys come first. |
| `prod` can be chosen for a run by hand, and joins the list of all environments once `environments/prod` exists. | Until then it fails with a clear message. A job that skips every step would show a green prod that was never planned. |
| Owner: `scripts/docker-run` for a machine and `.github/scripts/podman-run` for CI, instead of one script with a container engine setting. Scripts that only the workflow uses are in `.github/scripts/`. | Each does one job. CI needs podman because Docker does not see what buildah built; podman shares its store. |
| Owner: the image has no development tools, so CI runs the four checks that need none of them, and not `scripts/test`. | It is for CI. Agents run both checks before every commit. |
| CI works on a copy of the checkout in `$RUNNER_TEMP`. | A saved plan holds secrets in plain text. GitHub empties that folder after the job; the checkout of a self-hosted runner stays until the next one. |
| Owner: a run by hand chooses the environment and the options of `tofu plan`, and applies only on `main` with a checkbox. The options go in as `TF_CLI_ARGS_plan`. | OpenTofu reads that variable itself, so the text never reaches a shell. |
| The `Dockerfile` copies each tool from its official image onto Alpine. | The recipe of the OpenTofu docs: one line per tool, no download or checksum code, and every architecture. |
| No `scripts/init`: `scripts/plan` runs it every time. | Forgetting it after a new team folder was the one trap of the hand-typed commands. |

## 2026-12-22: no `data/` folder (SQ-196, owner)

The entries below this one name the old paths.

| Decision | Why |
|---|---|
| Owner: `data/` is gone. `data/platform` is `platform/`, `data/projects` is `teams/` itself, `data/schema/projects` is `teams/_schema/`, `data/README.md` is `teams/README.md`. | Once the teams had their own folder, `data/` was one more level without a job. |
| Owner: `platform/` stays shared by every environment. Rejected: the platform values in each root module. | Test and prod would hold two copies that drift apart, and `bin/check teams` could not look up a gate or profile name. |
| `platform/` keeps the JSON loaders; HCL is written in their place. | The bootstrap writes JSON only. |

## 2026-12-22: one folder per team (SQ-194, owner)

| Decision | Why |
|---|---|
| Owner: a team's definitions are in `teams/<team>/`: values in `data/`, and a folder of code `<project>/` for a project that needs more. This replaces `data/projects/<team>/`. | "I want all the definitions to live closeby but I agree that the data itself should be separate." Rejected: code inside `data/projects/<team>/`, because `data/` would no longer mean values only. |
| Owner: `teams/<team>/<project>/` may hold resources of its project. Root modules still have none. | Permissions, links and webhooks need no extra module for one user. |
| `data/projects` stays as the place that gathers and checks the team data. | Addresses and checks stay the same; only the `source` of each team changes. |
| Each root module calls the project folders in `teams.tf` and lists their keys in `team_projects`; a precondition in `outputs.tf` refuses a key that the data has too. | OpenTofu cannot find modules by itself, and an explicit call lets test have a project before prod. |
| Projects without an owner are in `teams/unowned`, projects to delete in `teams/cleanup` (SQ-195, owner asked for both). They are ordinary team folders without the `_` of the older layout. | `data/projects` skips a name with `_`. The team tag and portfolio list them in SonarQube without new code. |
| Not done: Terragrunt, a state per team. | One state per environment stands; a project folder can become a root module of its own when a team needs its own token. |

## 2026-12-22: onboarding by hand (SQ-191, SQ-193)

| Decision | Why |
|---|---|
| The worked example (platform in HCL, three projects) is the branch `onboarding-example`; `brief-layout` has the guide only, `data/README.md`. | The repository's own `data/` stays empty for the bootstrap. |
| Owner: "project as its own module" means that someone calls the modules directly, for finer control (SQ-193). It was a file of module calls in `environments/<env>/`; SQ-194 above moved it to `teams/<team>/<project>/`. | `data/` holds no resources and `modules/` no values. |

## 2026-12-22: one variable per value in every module (SQ-190, owner)

| Decision | Why |
|---|---|
| Owner: `modules/project`, `modules/application` and `modules/portfolio` take one variable per attribute, not one object. This replaces the row "take the project or application as one object" of 2026-12-21 below. | "The modules should not take in a data variable but all the needed variables individually." The price: a new attribute also touches the module call of every root module. |
| `tests/test_schema.py` checks that every root module passes each variable from the attribute of the same name. | The reason for the one object still holds: a dropped or crossed attribute passes every other check. |

## 2026-12-22: after the ponytail audits and the design review (WS-177, owner)

Three more independent reviews. The owner chose between the options of four findings.

| Decision | Why |
|---|---|
| Owner: team folders stay Terraform modules, as the brief has them. Rejected: plain folders of JSON files found with `fileset`, which the reviewer prototyped with identical output. | The brief. Consequence: a team's `.tf` files are code that every stack loads, so `CODEOWNERS` gives a team only its `generated/` folder. |
| Owner: portfolios are built in the `projects` stack, by `modules/portfolio`, after the projects and applications. The brief's table has them in `platform`. | In `platform` they made that stack load all project data, so one bad project file stopped platform plans, and a portfolio that lists projects needed the stacks applied in reverse. `platform` now reads `data/platform` only. |
| Owner: a project, its gate and profile associations, its binding and a quality profile are forgotten when they leave the data (`lifecycle { destroy = false }`), not guarded by `prevent_destroy` alone. | Removing a project is a reviewed plan (`8 to forget`) and no `tofu state rm` per environment. Proven on the testbed: the project kept its gate and six profiles, and came back as an import. OpenTofu-only syntax; TFLint accepts it. |
| A key rename and a profile rename still need one `tofu state rm`. | Proven on the testbed: after the rename the provider fails to read the old key's gate association (`Project … not found`) and the old name's editor grants, before any plan. |
| Removing `gate`, a language of `profiles` or the binding from a project leaves it as it is in SonarQube. | The price of forgetting; it is the brief's "absent means not managed". The guides say to name another gate or profile to move a project. |
| Owner: an environment is one root module with one state, `environments/<env>`, "at first". This replaces the stacks of every row here and below (`platform`, `profiles`, `projects`), and the brief's two stacks. | "Under environments/test I don't like multiple roots, there should be 1 and one state at first." One plan shows everything and one apply orders a new gate before the project that uses it. The price is that every plan reads every project. |
| `module.project` has `depends_on = [module.platform, module.quality_profiles]` in the root module. | A project names its gate and profiles by name, so OpenTofu sees no dependency; with separate states the apply order did this. |
| The modules stay apart (`platform`, `quality_profiles`, `project`, `application`, `portfolio`) and the adopt file is one list per kind. | A later split into several root modules is then a move of module calls and of adopt lists, with forget and import for projects and profiles. |
| Owner: `brief-layout` stays a standalone branch for now; nothing merges into `main` (SQ-98 holds the merge). | Reviewed and approved; the merge waits on the owner's word. |
| Owner (WS-178): OpenTofu manages which rules a quality profile activates and deactivates, by inheritance depth. This replaces "the rules of a quality profile are not managed" below. | The owner chose it over leaving rules in the UI. |
| `modules/quality_profiles` owns the profiles, their editors and their rules; `modules/platform` keeps gates, templates, settings and integrations. | Rules need the profile's server key, a reference inside one module. |
| Depths 0 to 4 are written out in `modules/quality_profiles/rules.tf`, one nested module `modules/rules` per profile; a deeper chain or a loop fails the plan. | OpenTofu has no recursion. One module instance per profile lets every rule of the profile name the same `terraform_data` in `replace_triggered_by`, which takes no `each.value`. |
| A profile's rules are replaced when the hash of its ancestors' rules changes. | Proven on the testbed: without it, a severity change in a depth-0 profile left its child and grandchild as SonarQube's cascade made them. With it the export equalled the data. The price is a moment without the rule in the child during the apply. |
| The bootstrap writes a severity or a param where it differs from what the profile would inherit (the parent's value, else the rule's default), not where it differs from the rule's default. | Found by the same test: SonarQube activates a rule without a severity at the parent's severity, so `{}` for "back to the default" silently became the parent's value on the next re-apply (4 rules on the testbed). 17 of 562 activations gained an explicit value. |
| Rule resources are destroyed normally, not forgotten. | A rule that leaves `activate` must be switched off. Consequence: retiring a profile switches its rules off, and a rename needs the old addresses forgotten by hand first (proven, 21 addresses). |
| Owner: the rule "no comments in code files" and `tests/test_no_comments.py` are gone. A comment says why where the code cannot. | 204 lines of hand-written lexers that failed on every new file type, and the reason for a provider workaround was far from its line. |

## 2026-12-21: the layout of the architecture brief (WS-177, owner)

The entries below this one describe the layout before WS-177: one root per environment, HCL project files, the
`sonar-iac` tools. They are history.

| Decision | Why |
|---|---|
| Owner: the repository follows the architecture brief (`git show 79dd04b:docs/work/WS-177/brief.md`): `data/`, `modules/`, `environments/`, two stacks per environment. `bin/`, `bootstrap/`, `tests/` and `docs/` stay next to them; no governance or other stack folders. | Asked for in the run of 2026-12-21. |
| Owner: `modules/project` is singular, called with `for_each`. Only `environments/test` is built; prod has a guide (`environments/README.md`). | The brief left the module shape open. |
| Owner: the only tool is the bootstrap, with three commands: one project, the platform, all. Everything else went: the issue form, cleanup, promote, rename, plan CSV, the GitHub workflows, the Dockerfile, SOPS, the `bin/tofu-*` wrappers. | "Overhaul all the tools to be simpler." |
| Owner: the stacks manage what the repository managed before, except per-project permissions and the catch-all of unmanaged projects. | Chosen from three options. |
| OpenTofu stays, with Terraform conventions (`terraform.tf`, `providers.tf`, `backend.tf`, `variables.tf`, `outputs.tf`). | The brief says Terraform; the repository, its lock files and its tests run OpenTofu 1.13. |
| Project keys stay as they are in SonarQube. `data/projects` refuses a key in two team folders. | The brief left the key format open. A renamed key breaks every scanner configuration. |
| A project file holds its `key`; the file name is free. | SonarQube keys often hold `:`, which a file name cannot hold on Windows. |
| The platform data is JSON in `data/platform/generated/`, read by one-line `.tf` loaders. The brief shows `.tf` value files. | The bootstrap writes JSON with the standard library; an HCL writer with `tofu fmt` alignment and escaping was 400 lines. JSON values are inert, the brief's own reason for the project files. |
| `teams.tf` holds the team registry, apart from `main.tf`. | The bootstrap rewrites the registry when it adds a team folder; the aggregation logic stays hand-written. |
| Reference checks are in `data/projects` (output preconditions), not a data source per project. | A typo in a gate or profile name fails offline; a data source per project is one more API read per project per plan. |
| `alm` and `repo` are optional, both or neither. The brief marks them required. | An instance has projects without a binding. |
| Imports are static `import` blocks with `for_each` over `var.adopt`, the per-environment list of what exists (`adopt.auto.tfvars.json`). No generated `imports.tf`. | The bootstrap needs no knowledge of resource addresses, and prod and test import from the same blocks. |
| Only gates, profiles, permission templates, portfolios, projects and applications are imported. | The rest is re-applied with the same values; fewer import ID formats to keep right. |
| The rules of a quality profile are not managed; the stacks manage the profile itself, its parent, default flag and editors. Before, `activate` and `deactivate` were data. | Found on the testbed, 2,245 projects, 66 profiles: SonarQube copies a parent profile's rule change down to its children. The first apply, which applies every rule again, failed on 2 deactivations in a random order, and with deactivations ordered after activations it removed 3 activations in 2 grandchild profiles (`DOCKER profile 52`, `TERRAFORM profile 42`). The second plan showed `No changes`: the provider does not read a lost activation back. A correct apply needs one resource tier per inheritance depth, and a parent's later change would still undo its children unseen. The owner decides whether to build that (WS-178). |
| `count` for the optional gate association and binding of a project. The brief says never `count`. | Its reason is unstable list indexes; an optional single resource has only `[0]`. It is the Terraform idiom. |
| Projects and quality profiles carry `prevent_destroy`. The brief names projects only. | A profile's rules exist only in SonarQube (WS-178), so a destroyed profile cannot be built again from the data. Found by the independent audit. |
| `modules/project` and `modules/application` take the project or application as one object (`project = each.value`). | The audit showed that a dropped or crossed attribute in a root module passed every check. With one object a root has nothing to wire, a new attribute touches the schema and the module only, and the module's test covers every attribute. |
| The bootstrap stops when `MISE_ENV` is set and differs from `--env`. | The audit: nothing else ties the connection in use to the adopt files that are written, and after a clone prod's token works on test. |
| `tests/test_schema.py` keeps the project type of the schema and of `modules/project` the same. | The type is written twice, as the brief's layout asks, and a type conversion drops an attribute that only one has without an error. |
| The bootstrap does not export `sonar.auth.*` settings; it lists them under `Left as is`. | A second audit: sign-in endpoints and app IDs differ per environment, and in the shared data prod's first plan would set test's. Unmanaged is the safe side; an environment that wants one managed states it in its root module. |
| `bin/check data` plans `data/projects`. | Two reviewers showed that `tofu validate` does not run output preconditions, so an unknown gate or a key in two teams passed the checks unless a root test happened to load the real data. |
| `CODEOWNERS` has example handles and no team lines. | The brief's ownership table; the real handles are the owner's. |
| No permission template per team. The brief has one per team, matched by key prefix. | Project keys stay as they are, so no prefix names a team. `permission_templates.json` takes a template with a `project_key_pattern` when a team's keys do share one. |
| The modules ask for the provider `>= 0.16.30`; the root modules pin `= 0.16.30`. | The Terraform convention: a module states a minimum, the root and its lock file fix the version. |
| The bootstrap takes the team from `--team`. The match of projects to GitHub repositories and custom properties went. | "Simpler" tools; a project file moves between team folders with `git mv`, without a state change. |
| No `bin/tofu-*` wrappers: `tofu -chdir=environments/<env>/<stack>`. | The brief: applied by hand. The wrappers existed for SOPS, the plan guard and CI. |

## 2026-12-14: the HashiCorp style guide (SQ-186, owner)

| Decision | Why |
|---|---|
| Owner: the `.tf` files follow https://developer.hashicorp.com/terraform/language/style, generated files included. | Asked for: "Bring it to accordance with the style guide." |
| `checks.tf` (SQ-185, earlier today) is gone again: its output and `unmanaged_checked` are in each root's `outputs.tf`, which the bootstrap generates with them; `prod_host` is a local at the top of that file. | The guide: every `output` block in `outputs.tf`; a local used by one file sits at its top. A `check` block would only warn. |
| `backend.tf` per root; `terraform.tf` is now the same in every root and joins the same-root check. The data folders' generated `terraform.tf` gets `required_version`. | The guide's file names. |
| `nullable` goes after `sensitive` in a variable. | The guide does not place it. |
| `tests/test_tf_style.py` enforces what `tofu fmt` and TFLint do not (order, placement). TFLint 0.66.0 is in `mise.toml`, the `Dockerfile` and `bin/check`, with three rules off; the README's "OpenTofu style" says which and why. | The guide recommends a linter; none of its rules checks block or argument order. |
| No `README.md` per module. | The guide asks for one per repository; the modules are described in the root `README.md` (one home per rule). |

## 2026-12-14: no `base.tfvars.json`, no mise tasks for `bin/` (SQ-184, SQ-185, owner)

| Decision | Why |
|---|---|
| Owner: `environments/base.tfvars.json` is gone "for now"; each environment's `terraform.auto.tfvars.json` holds its whole platform data, as ordinary root variables. This replaces the base of 2026-11 below. | Simpler roots: no merge, no second layer. The cost, accepted: `prod` and `test` share no platform data, a change is made in each file. |
| The file stays JSON (`terraform.auto.tfvars.json`), not an HCL `terraform.tfvars`. | `jq` in `bin/tofu-functions.sh` and the Python tools read it, and the bootstrap writes it. |
| Gone with the merge: `null` removing a key, `new_code_period = { type = "NONE" }` (unset now means not managed), and the unknown-key check. The variables carry the defaults; `sonar_host` is required. | Nothing is left to opt out of. OpenTofu warns, and does not fail, on a key no variable declares. |
| `base.tf` is `checks.tf`: the prod-host and one-default-gate preconditions. | The file merges nothing any more. |
| `generate-config` writes the platform data whole into the source's file and keeps its `sonar_host` and URLs when the fetch has none. When `prod` is not the source, `generate-imports` for `prod` copies the source's platform data under what prod's file sets, with prod's own host and URLs. Any other environment's file is copied by hand. | The SQ-168 flow (test first, then prod) needs prod to have platform data; a third environment is rare and its instance differs anyway. |
| Owner: no mise task wraps a `bin/` script; the docs name the scripts. The `sonar-iac` and bootstrap tasks stay. | The owner runs the OpenTofu scripts directly. `.mise.local.toml` then needs an activated mise shell or `mise exec --`. |

## 2026-12-10: back in Backstage, docs staying put (SQ-183, owner)

| Decision | Why |
|---|---|
| Owner: the repository is in the owner's Backstage again (`catalog-info.yaml`, `mkdocs.yml`), and the docs stay next to the code, as SQ-169 left them. | The owner wants the docs and the diagrams in Backstage without moving them. |
| The site is `README.md` (copied to `docs/index.md` by Backstage's build) and the pages of `docs/`; `bootstrap/README.md` and the environment READMEs are not in it (owner). | MkDocs reads only `docs/`; inlining or moving them was offered and declined. |
| No `mkdocs` dependency, no `bin/check docs`: one test checks that every page of `mkdocs.yml` exists. | Backstage builds the site; the link test of SQ-169 already checks every link in the repository. |
| `spec.owner` is `household-ops`, not SQ-164's placeholder. | It is the owner's own catalog. |

## 2026-12-10: `bin/copy-over` (SQ-181)

| Decision | Why |
|---|---|
| The revision the owner's copy holds is the line `copied=` of `bin/copy-over`, set by an agent when the owner reports a copy (owner). | One place, in the script the owner runs; no new top-level file. |
| An update overwrites a file only when the copy there is byte for byte the one of `copied`; else it is listed to merge by hand. `--from-scratch` never overwrites. A file deleted here is listed, never deleted there. | The other repository holds edited settings (`bootstrap/bootstrap.yaml`), generated data and its own `bin/`; the script must not destroy them. |
| `keep=(environments/prod .github)` is skipped in both modes, whole. | The owner's other repository has its own prod root and CI (owner); a new `.tf` file in that root or a new workflow would change them. Its `bin/` is merged file by file, since the tools need this repository's scripts. |
| Files come from `HEAD` (`git archive`), not the working tree; nothing is committed in either repository. | Only what a push holds is copied (owner: no commit, no history). |

## 2026-12-09: `manage_profile_rules` leaves profile rules unmanaged (SQ-178, owner)

| Decision | Why |
|---|---|
| Setting `manage_profile_rules`, default `true` (today's behaviour). With `false`, `fetch` skips `rules/search` / `rules/show`, and `generate` writes profiles without `rules` even if the raw data has `active_rules`. | Faster fetch, no rule-data errors such as `KeyError: 'plsql:S2278'`; some setups keep rules in the UI. |
| `fetch-sonarqube` takes `--settings`; the steps pass it as they do for `fetch-github`. A log line says the rules were not fetched; the report lists each profile under "Not managed". | One way to read settings; `quality_profiles.json` stays a plain list. |
| Nothing is changed in `imports.py` or `resources.py`: imports come from the generated files, which then hold no rules. | An old state's rule activations have no partner, and `moved:generate --forget-unmatched` forgets them (`removed`, `destroy = false`); a test covers it. |
| Turning it on later: `true`, `fetch`, `FORCE=1 … generate`. | Generate only writes rules the raw data has. |

## 2026-12-09: the SonarQube fetch resumes and never drops a profile rule (SQ-177)

| Decision | Why |
|---|---|
| A rule that `rules/search` lists without its activation for the profile (no `actives`, no entry, no `qProfile`) is read with `rules/show?key=&actives=true`; if still missing, the fetch stops naming profile, rule and endpoint. | A dropped active rule makes the first plan deactivate it; an invented one is worse. Owner's instance: `KeyError: 'plsql:S2278'`. |
| More than 10,000 active rules in one profile stops the fetch with a clear error; no paging by language or repository. | Elasticsearch refuses `p*ps > 10000`; a profile has one language and SonarQube has far fewer rules per language, so the case is not real and the code for it would be untested. |
| Each file is written when its area finishes, through a temporary file and a rename; `--skip-existing` / `SKIP_EXISTING=1` keeps existing files. The three project files count as one area, so a missing one refetches the projects. | The project fetch is slow and was lost with the whole run. A crash never leaves a half file that skipping would trust. |
| With the projects skipped, `measures.json` takes its keys from `projects.json` and `unreadable.json`. | Same keys as a full run. |

## 2026-12-09: a profile with `/` is managed; assigning one is refused (SQ-176)

| Decision | Why |
|---|---|
| `modules/profile` accepts `/` in the name, as `modules/gate` does. | The profile is imported by its server key, so only the association breaks; refusing the profile stopped the whole plan. |
| `modules/project` validates `quality_gate` and `quality_profiles` (the one place a project's or a team's settings become association resources) and names provider 0.16.30's ID split and `needs_rename.csv`. | A team's value reaches the module through the same variables, so one check covers both. Without it the profile association silently leaves the state and is replanned each time. |
| The wiring fixture holds a profile `Foo XX/YYY`; its root test asserts it. | `tofu test` in `bin/check` plans a generated-shaped profile with `/`; no bootstrap test needed. |

## 2026-12-09: `unmanaged_rules` is a hand-edited `unmanaged_rules.tf` per root (SQ-175, owner)

| Decision | Why |
|---|---|
| `environments/<env>/unmanaged_rules.tf` holds `locals { unmanaged_rules = {...} }`, `{}` active, presets commented; the only file allowed comments (`tests/test_no_comments.py`). The root variable is gone; `modules/unmanaged` keeps the validation. | Owner: the maintainers edit the rules by hand, with examples at hand, not in JSON. |
| `unmanaged_rules.tf` is per root, not compared by `check same-root-files`; `example` has one although it has no `unmanaged.tf` (it shares `variables.tf` only); the wiring fixture symlinks prod's. | The rules differ per instance; the file set is the same in every root. |
| The tools read it with `hcl.locals_value` (`Repository.unmanaged_rules`); a missing file is `{}`. A `terraform.auto.tfvars.json` with the key stops every tool (`load_platform`) naming the new file. | The key can no longer reach OpenTofu from JSON (undeclared variable), so a stale one must be loud. |
| The prod root test no longer sets rules; `modules/unmanaged/tests` (`projects_and_rules`, `built_in_link`, `link_without_scheme`) keeps the coverage. | A root test cannot set a local, and the module is where the rules take effect and are validated. |
| The SQ-156 contract lists the new file in place of the variable. | It states the interfaces until SQ-156 closes. |

## 2026-12-09: `bin/` runs OpenTofu, `tools/` holds the tools (SQ-173, owner)

| Decision | Why |
|---|---|
| `tools/src/sonar_iac`, `tools/tests` and `tools/bin/` (`issue-request`, `cleanup-request`, `cleanup-scan`, `sonar-usage`, `gh-*`) are the day-to-day tools; `bin/` keeps the OpenTofu scripts and `check`, `test`, `in-image`. Commands and mise tasks keep their names. | Owner: `bin/` holds only what runs the plan. |
| `tests/` keeps the repository-level tests, `tests/bin/test_bin.py` (it also covers the scripts of `tools/bin/`, which share its helpers) and `tests/fixtures/wiring`, which `bin/check` runs and `tools/tests/test_folders.py` reads. Tools' tests import `tools.tests.helpers`, like `bootstrap.tests.fakes`. | One file of shared bash-test helpers, and one fixture, instead of two copies. |
| `tools/bin/sonar-usage` sources `bin/tofu-functions.sh` by `../../bin`. `pyproject.toml` sets ruff's `src` to `.` and `tools/src`, so `sonar_iac` stays first-party in import order. | The connection helpers have one home; import order does not change. |

## 2026-12-09: a promoted view is imported by the other roots (SQ-171 follow-up, owner)

| Decision | Why |
|---|---|
| `promote --view KEY` appends an `import` block (id: the key) to every other sharing root's `imports_promoted.tf`. | Owner: prod is a copy of test, so it has the view; phase 4 then needs no bootstrap run. A root whose instance lacks the view fails its plan on that import, and the block is deleted there. |

## 2026-12-09: a root's own views, promoted into `data/` (SQ-171)

| Decision | Why |
|---|---|
| Views read `local.view_projects` (in `unmanaged.tf`): `local.projects` and `module.unmanaged.keys`. `main.tf` of every sharing root and the bootstrap's `main.tf` pass it to `data/applications` and `data/portfolios`. | A view may name a catch-all project; `unmanaged.tf` is in every sharing root, `main.tf` must stay the same in all of them. |
| A root's own `applications/` and `portfolios/` are called from its generated `teams.tf` as `module.own_applications` and `module.own_portfolios`; own portfolios get `merge(module.applications.all, module.own_applications.all)`. | No hand edit of `main.tf`, which every sharing root shares; the folders exist only in some roots. |
| `generate --into` (and a source other than prod) writes a view to the root's own folders when it is not in `data/` and names a project or an application `data/` lacks; a view over `data/` only stays `data/`'s. The run's "Views waiting" section is now the own run's. | A view over `data/projects` alone is written to `data/` by the data run; two copies would be two objects with one key. |
| A view is promoted on its own: `promote ENV --view KEY`, not with its team. It keeps its module name (refused on a clash) and gets a `moved` block from `module.own_<kind>` in the root's `moved_projects.tf`. | Each view is its own change to prod; the name keeps `generate-imports`'s address (`in_data`, from the model) right. The move is one-time, as the other blocks of that file. |
| `promote --view` checks every sharing root: each project in a team folder it runs or in its catch-all map; a portfolio's applications in `data/applications`. | Prod's check is the item's; another sharing root would fail its plan on the same missing key. |
| Prod adopts a promoted view through the bootstrap (`mise run bootstrap -- all prod`: `generate-imports` imports every `data/` object prod has; an import of an object in the state is a no-op). Not a hand-written import in `promote`. | `promote` cannot know whether prod has the view (local files only); the bootstrap reads prod. Owner may prefer another path (e.g. views in the catch-all). |
| `reset ENV` also deletes the root's own `applications/` and `portfolios/`. | They are bootstrap output, as its own team folders. |

## 2026-12-09: `folders` moves keys out of a catch-all (SQ-170)

| Decision | Why |
|---|---|
| `sonar-iac folders` drops a key from a root's map only when a team folder that root runs defines it, and appends its moves to that root's `moved_unmanaged.tf`; `promote` writes there too (no longer `moved_projects.tf`), and no longer touches the map of a root that does not run the folder. | One rule for the bootstrap and `promote`; a root that does not run the folder has no address to move to. `moved_projects.tf` is deleted once applied, the catch-all moves stay. |
| `folders --check` reports the map and `moved_unmanaged.tf` as stale instead of failing with its own message; the plan's `unmanaged_checked` message now says `mise run folders`. | The files are generated output like the others. |
| A move in `moved_unmanaged.tf` from a key that is in the map again is dropped by `folders`; `generate-unmanaged` runs `folders` after it writes the map. | OpenTofu 1.13 refuses a `moved` block from an instance the configuration declares ("Moved object still exists"; checked offline with `terraform_data`), e.g. a project deleted from the code and taken back into the catch-all. |
| `generate-imports` leaves out every address a `moved` block of the root's `moved_unmanaged.tf` moves to; the project's other objects are still imported. | Those objects are in the state through the move; the other resources of the project (links, settings, profile associations, other grants) are not. |
| Not checked with the real provider here (no API stub in the repository); the move itself is the one SQ-157 checked. Left to the testbed run (SQ-162). | No stub to reuse; SQ-163 would add one. |
## 2026-12-09: migrate an existing state into phase 1 (SQ-172)

| Decision | Why |
|---|---|
| `moved:generate` pairs an old resource with a planned import too (the catch-all's `module.unmanaged.sonarqube_project.this["<key>"]`, any `imports.tf` entry), not only with a create, and writes a `moved` block. | Checked offline with the real provider: OpenTofu skips an import whose target is in state after the move; the plan has 0 to import for it. |
| A force-new difference whose partner is imported writes a `removed` block only, no import. | The partner's own import block adopts the object; a second import to the same address is an error. |
| New rule key `forget_on_change`, set for the gate and profile assignments: a different gate or profile forgets the old assignment and the new one is created. | An import reads the current gate, and the provider plans a replace: 1 to destroy (seen offline). The create only selects the gate. |
| `removed` blocks take the address without any instance key (`module.proj.sonarqube_x.this`). | OpenTofu refuses a module instance key in `removed` ("Module instance address with keys is not allowed"); the old code kept the module keys. Moves run first, so only what is left at that address is forgotten. |
| The guide keeps `imports.tf` through the migration and uses `--forget-unmatched` as the mode for phase 1; it does not use `generate-imports --only-creates`. | With imports as partners, the moved objects skip their import, and the forgotten ones (another provider) are imported by it; `--only-creates` would drop exactly those. |
| The guide points the root at the old backend (the owner's wording) rather than pushing the state into the new workspace. | One state, no copy that can go stale. The backup is `tofu state pull`. |
| No `replace-provider` for `registry.terraform.io/jdamata/sonarqube`. | OpenTofu 1.13.9 plans it as `registry.opentofu.org/jdamata/sonarqube` and moves pair; checked offline. A mirror host of the same provider needs it. |

## 2026-12-09: docs back next to the code (SQ-169, owner)

| Decision | Why |
|---|---|
| Owner: the docs go back into `README.md`, `bootstrap/README.md`, `docs/TOOLS.md` and `environments/<env>/README.md`, structured as before SQ-164; no Backstage/TechDocs site for now (`mkdocs.yml`, `catalog-info.yaml`, the `docs` group, `bin/check docs` removed). | The docs were better next to the code. |
| The pages' current text moved back, edits since SQ-164 kept; the pages SQ-164 added became README sections: "Quick start for teams" and "Onboarding and promotion" at the top of the how-to guides, "Edit the project file" before "Bind a project to a GitHub repository"; the index tables joined the READMEs' "You want to" tables. The one-line page summaries were dropped. | Nothing written for the site is lost; one home per topic again. |
| `tests/test_layout.py` checks that every relative link and anchor (GitHub's slugs) in a tracked Markdown file resolves, except `docs/work/` and targets outside the repository. | It replaces `mkdocs build --strict`'s link check. |

## 2026-12-09: prod after test (SQ-168)

| Decision | Why |
|---|---|
| `generate-imports --env <main>` writes the main environment's own host and URL settings, from its own fetch, when it is not the source; any other non-source environment keeps them by hand, as before. | The item's scope (prod after test); the default prod-first flow does not change. `generate-imports` is the part every adopt runs and already reads that fetch. |
| `reset` puts back any environment's `terraform.auto.tfvars.json` it has a starter copy of, not only the source's. | Prod's file is now written by the bootstrap too. |

## 2026-12-09: the bootstrap's source environment (SQ-167)

| Decision | Why |
|---|---|
| `source_environment` is a key of `bootstrap.yaml` (`Settings`), read through `settings.source(cfg, --settings)`; `Config.main_environment` stays the tools' default environment. | The source is the bootstrap's concern; `src/sonar_iac` never sees it. |
| A source other than the main environment runs `generate-config` twice over one `Writer`: `--onboard none` on `data/` (its host into its own `terraform.auto.tfvars.json`), then as `--into <source>`. Its report keeps the second run's sections and the first's "Views waiting". | Reuses both existing paths; the record (model.json, written.json) starts over only once, so `--force` keeps both parts. |
| A view waits until its projects are all in `data/projects`. | Prod's root has only `data/projects`; a view naming a project of test's own folders would fail prod's plan. |
| `generate-imports` of a non-source environment imports only the objects of the source's model whose file is in `data/`. | The source's model also holds its own folders' projects, which the other root does not have. |
| `generate-imports` and `reset` take `--settings`; the steps pass it. | Both need the source. |

## 2026-12-09: the rename to prod (SQ-166)

| Decision | Why |
|---|---|
| The remote backend's workspace of `environments/prod` is `sonarqube-prod` (was `sonarqube-main`). | The name follows the environment; an existing state under the old name is moved by hand (`tofu state pull` / `push`) or the workspace renamed in the backend. |
| `Config.main_environment` keeps its name and meaning (the default environment of every command, now `prod`); prose still calls it "the main environment". | It is the setting, not the environment's name; renaming it would touch every tool for no behaviour change. |
| Tests that used `prod` as a second, extra environment use `live` now. | `prod` is the default environment. |

## 2026-12-09: test first, prod renamed (SQ-165, owner)

| Decision | Why |
|---|---|
| The platform is bootstrapped from test; prod is onboarded after it, its projects into its catch-all, then promoted team by team. | The owner tries the solution on test first. |
| The environment `main` is renamed `prod` now; the git branch `main` keeps its name. | The owner's environments are `test` and `prod`. |
| No difference report between test and prod: the first prod plan shows any drift, and the owner reviews it. | Test is a copy of prod's database. |
| Projects only on prod go to prod's catch-all. | As every project not onboarded yet. |
| Nothing in this repository targets the owner's real prod: the owner copies these changes into another repository, whose prod keeps working until the cut-over. | Owner's constraint. |

## 2026-12-09: the docs site (SQ-164)

| Decision | Why |
|---|---|
| The docs are a MkDocs site in `docs/` with only `techdocs-core` as plugin, and `catalog-info.yaml` uses `backstage.io/techdocs-ref: dir:.`. | That is what every Backstage's TechDocs builder runs; no theme or plugin of our own to install. |
| Content moved out of `README.md`, `bootstrap/README.md`, `docs/TOOLS.md` and the environment READMEs; those READMEs now only link into `docs/`. | One home per topic. MkDocs reads only `docs_dir`, so a page left outside would not be published. |
| Pages are grouped by audience (getting started, user guide, maintainer guide) and by kind (reference, explanation); each starts with a short summary. | Teams find their tasks without the maintainer material; the summary answers the quick question, the sections below go deep. |
| `bin/check docs` builds the site with `--strict` and anchor validation. | A moved heading or a missing nav entry breaks links silently otherwise. |
| `mkdocs-techdocs-core` is a dependency group (`docs`) installed by default. | CI's image runs `uv sync --frozen`, so the check needs it there too. |
| `catalog-info.yaml`'s `spec.owner` is the placeholder `sonarqube-maintainers`. | The owning group is the adopter's; Backstage accepts any reference. |

## 2026-12-09: own folders, promote and onboarding into test (SQ-158, SQ-159)

| Decision | Why |
|---|---|
| A key defined in a root and in that root's map fails `folders`; a key defined in test and still in main's map is allowed. | That is the staged state: test owns the project as code, prod still holds it in the catch-all. |
| `promote` moves a grant or the gate only when both the root's `unmanaged_rules.tf` and the resolved definition set it; the rest resets (owner). | A `moved` block to an address the definition does not create would be an error. |
| Issue create and rename refuse a key that is in any catch-all map. | The project exists in SonarQube; it is taken over by the bootstrap and `promote`, not created again. |
| The bootstrap's `generate` drops from every map the keys a data file now defines (`folders.drop_defined`) before it regenerates the folders. | Otherwise onboarding a project fails the folders' own check until `generate-unmanaged` runs. |
| `generate --into <env>` keeps the shared imports (platform, gates, profiles, data/ projects) in that environment's `imports.tf`. | A plain `generate <env>` followed by `--into` would otherwise drop the first set before it is applied. |
| `reset <env>` also deletes `environments/<env>/projects/` and regenerates the folder files. | They are bootstrap output; left behind, the next imports would not cover them. |

## 2026-12-09: the catch-all module (SQ-157)

| Decision | Why |
|---|---|
| A catch-all grant leaves out what `modules/project` leaves out: `codeviewer` and `user` on a public project, `architectureadmin` always; a grant left empty is not managed. | The grant then plans no change when it moves into the team's project at promotion, and SonarQube refuses those permissions on a public project. |
| `unmanaged.tf` also holds an output, `unmanaged_checked`, that fails the plan on a key both in `var.unmanaged` and in a team folder. | Two addresses for one project: the import would fail, or two resources would hold it. |
| `module "unmanaged"` depends on `module.platform` and `module.gates`. | The groups and the gate it names may be created in the same apply, as for the team modules. |
| `modules/unmanaged` refuses a guide link with a built-in type name or a URL without a scheme. | As `modules/project` does for its links. |
| The root test overrides `module.unmanaged`; the import is checked offline. | OpenTofu 1.13.11's mock provider crashes on an `import` ("Importing is not supported in testing context"). Checked with the real provider against a stub API: `import` with `for_each` into the module plans `2 to import`, a name changed in the UI plans no update, and a `moved` block from `module.unmanaged.sonarqube_project.this["<key>"]` to a team module's `sonarqube_project.this` plans `0 to destroy` (without it: `1 to destroy`, stopped by `prevent_destroy`). |

## 2026-12-09: staged onboarding through test (SQ-156, owner)

The owner chose these in the session; the rest of SQ-156 follows `docs/work/SQ-156/contract.md`.

| Decision | Why |
|---|---|
| A project not onboarded yet carries a guide link, not a tag. | Tags are one list: a catch-all tag would own every tag and revert UI edits. A link adds to the UI's links. |
| Test's own team folders are generated from test's own fetch. | Test is onboarded from its raw data; prod's plan at promotion shows every difference as the change to the standard. |
| The catch-all enforces group permissions and a quality gate, nothing else. | Owner's choice of rules. |
| At promotion, what the team's definition does not set is destroyed and resets in SonarQube. | The definition is the truth once a team is promoted. |

## 2026-12-09: delete by forgetting, guard every destroy (SQ-100, SQ-101)

| Decision | Why |
|---|---|
| `prevent_destroy` stays on the project, the profile and the permission template. | It still stops a replace while the module block is there, also in a `tofu apply` run outside `bin/tofu-*`. Its cost, that an apply-mode `tofu test` can't destroy at its end: the project and profile modules take it as the `prevent_destroy` input (default `true`), which only their tests set to `false` (SQ-147). Dropping it stays possible, as `bin/project-guard` now covers every delete and replace of the three types, and of applications and portfolios, in `bin/tofu-plan` and `bin/tofu-apply`. |
| `bin/tofu-apply` runs the guard on `tofu show -json` of the saved plan, and stops with exit 2. | The plan file can come from anywhere (an old run, a hand-made plan); the apply is the last point before SonarQube. |
| The guard keeps its name `project-guard`. | Renaming touches CI, docs and tests for no behaviour change. |
| A delete appends `removed { … destroy = false }` to `moved.tf` of the project's team folder (`data/quality_profiles/moved.tf` for a profile), not to each root. | One file serves every environment that calls the folder; checked offline on OpenTofu 1.13: a removed module planned `0 to destroy, 1 to forget`, also after a `moved` block to the same name, and is a no-op where the state lacks it. |
| The `removed` blocks stay; `free_module` never gives a removed module name to a new project. | OpenTofu refuses a module block a `removed` block names ("Removed module block still exists"); an environment applied later still needs the block. |
| `.reports/delete_in_sonarqube.csv` keeps `key` and `name` only. | The `state_rm` column has nothing to hold. |

## 2026-12-08: what the no-comments rule allows (SQ-108)

- `.terraform.lock.hcl` keeps the two header lines `tofu init` writes: it would write them again on every init.
  `tests/test_no_comments.py` allows exactly that header.
- The `# BEGIN` / `# END` markers `moved:generate` writes into `moved.tf` stay: they find the generated part of a
  hand-written file, and `moved.tf` is never committed.
- The `# noqa: E731` went without a code change: ruff selects no `E` rule, so they did nothing.
- `DL3008` is off for the whole Dockerfile in `.hadolint.yaml`: hadolint's config can't name one instruction.

## 2026-12-08: the refactor on the testbed (SQ-93, branch `refactor`)

A throwaway worktree of `refactor`, a local backend override, the testbed's restored backup (2244 projects), a
fresh fetch. Every plan matched what `generate` printed, with 0 to destroy, and `bin/project-guard` passed each.

| Run | `generate` printed | Plan |
|---|---|---|
| `ONBOARD=none` | 196 import, 622 add | 196 import, 622 add, 1 change, 0 destroy; applied. |
| `ONBOARD="s10 acme:ledger-393"` | 82 import, 22 add | 82 import, 22 add, 6 change (project `setting`), 0 destroy; applied. |
| `ONBOARD=s1` | 51 import, 15 add | 51 import, 15 add, 3 change (project `setting`), 0 destroy; applied. |
| `FORCE=1 ONBOARD=none` | 329 import, 659 add | No changes. |
| Issue `team` (`s9001`, through `bin/issue-request`) | — | No changes. |
| Issue `create`, from an issue body (`ISSUE_BODY`) | — | 4 to add, 0 destroy; applied (see below); then no changes. |
| Issue `move` of `Acme-Labs:search-913` from `s1` to `s10` | — | 19 moves, 1 update (the tag `service-1` to `service-10`), 0 destroy, as in SQ-82; applied; then no changes. The `moved` block was written to `main` and to `test`. |
| `bootstrap:reset` with the state in place | — | Refused: `bin/tofu-state main` counted 383 resources. |
| `bootstrap:reset` with an empty state | — | Every tracked file as committed (`git status`: only the worktree's own plan files and the two `moved_projects.tf`). |
| Clean bootstrap, `ONBOARD=none` | 196 import, 622 add | 196 import, 622 add, 0 change, 0 destroy; applied. |
| A medium set: 168 projects (7 teams, `_conflict`, 45 each of `_cleanup` and `_unowned`) | 1106 import, 116 add | 1106 import, 116 add, 81 change (`setting`, `tags`), 0 destroy, in 23 s; applied; then no changes. |
| `bootstrap -- all test`, against the same instance in its own state | 1302 import, 738 add | 1302 import, 738 add, 81 change, 0 destroy: `main`'s two stages added up. It wrote `.bootstrap/test/` and `environments/test/imports.tf`, and no other file. Only `SONAR_HOST_TEST` and `SONAR_TOKEN_TEST` pointed at the instance. |
| Everything else on `main` (2077 projects) | 12686 import, 3329 add | 12686 import, 3329 add, 1153 change, 0 destroy, in 4 min 47 s. Not applied. |

The clean bootstrap adds up to SQ-82's first plan: 13988 import and 4067 add are its 13987 and 4062 plus the project
the issue created (1 import, 5 grants), and 1234 project updates are its 1233 plus the tag of the moved project.
`bin/tofu-check prod` and `bin/tofu-check test` pass in that worktree.

Where the numbers differ from SQ-83's, the instance differs, not the code: the snapshot SQ-83 fetched had the
template description already updated and `Acme-Labs:search-913` tagged `service-10` (its 0 and 4 changes against 1
and 3 here). The old and the new code, run offline on today's snapshot through the same five stages, write the same
`imports.tf` and `written.json` at every stage (196, 82, 51, 329 and 13987 import blocks) and the same data files,
but for the first line of the generated files (SQ-86).

| Decision | Why |
|---|---|
| The checks before this one used no live plan: old against new code offline on a raw snapshot (`bootstrap/try.sh`, and the stages with `generate-config` / `generate-imports`), fake snapshots in the tests. | The owner, 2026-12-08: no long testbed waits while working. A generator that writes the same bytes plans the same. |
| Here, staged onboarding keeps the live plans small: the platform, then a chosen set of 168 projects that covers every folder kind and the oddities (links, settings, public, user grants, other main branch, own new code period, keys without `:` and with upper case). One plan of everything at the end. | The instance stays the big backup, which the final verification needs. The testbed's tasks offer no smaller dataset and one snapshot file, so a medium instance made by deleting projects would have cost a restore before and after. The key list and its script stayed in the scratchpad. |
| The full plan was not applied. | The item asks that each plan matches; the medium set was applied and planned again. |

Found on the way, neither from the refactor: the apply of a project created by an issue failed on the testbed
(`Insufficient privileges` when the provider read it back), because the token's user gets *Browse* there through a
group granted per project, not through the default template (README, `SONAR_TOKEN`); after that grant and a
`tofu untaint`, it applied. And a move planned while `imports.tf` was still there fails on the old address: delete
`imports.tf` once applied, as the guide says.

## 2026-12-08: CI as scripts in one image (SQ-92, branch `refactor`)

Built on the owner's decision (below: CI without mise, in one image).

| Decision | Why |
|---|---|
| Six workflows: `checks.yml`; `ci.yml`, which calls the reusable `environment.yml` once per environment; `issue-to-pr.yml`, `cleanup-to-pr.yml`, `cleanup-scan.yml`. `ci.yaml` and `ci-mise.yaml` are gone. | One workflow per event, one reusable part for the environment. No composite setup action is left to write: `bin/in-image` builds the image itself. |
| Only `actions/checkout`, `actions/upload-artifact` and `actions/download-artifact`, each pinned to the commit of its newest release (looked up with `git ls-remote`). | The owner: standard actions only. |
| `stefanbuck/github-issue-parser` is replaced by `issue_form.parse_body`: the issue's body is read with the committed form (`### <label>`, then the answer). `ISSUE_JSON` still works, for a machine. | 15 lines, and the form that wrote the issue is the one that reads it. |
| `peter-evans/create-pull-request` is replaced by `bin/gh-pull-request`: `git add --all`, a commit as `github-actions[bot]`, a forced push of the branch, `gh pr create` or `gh pr edit`. The tools write the title and body as files (`--pull-request DIR`); `--github-output` is gone. | Git and the runner's `gh` do it in 20 lines. No change means no pull request, as before. |
| Scripts that need `gh` are named `bin/gh-*` and run on the runner; everything else runs in the image, which has no `gh` and never gets `GH_TOKEN`. | The token that writes to GitHub stays out of the container that runs repository code. |
| `bin/check` holds the checks as functions and runs them all; `.pre-commit-config.yaml` maps each to the files that trigger it; `bin/check` runs `bin/check`, no longer `pre-commit run --all-files`. | CI needs the checks without pre-commit, and one list of checks, not two. |
| Every plan runs in the GitHub Environment `<env>-plan`, every apply in `<env>`. Before, a push to `main` planned in `<env>`. | Plan and apply are separate jobs with separate secrets, and the approval of `<env>` is the review of the plan. No condition on the event in the workflow. |
| The plan travels as an artifact sealed with AES-256 (`bin/plan-file`, `openssl`), key `PLAN_KEY` or else `SONAR_TOKEN`, with the plan's SHA-256 inside (SQ-99: AES-CBC alone let about 1 wrong key in 256 decrypt to garbage). | A plan holds the secrets and an artifact is readable by everyone who can read the repository. Reusing the token asks nothing new of the owner; a wrong key stops the apply. |
| The concurrency group `tofu-<env>` is on the calling job, so it covers plan and apply together. | Another run can't plan between the two. |
| `ci.yml` skips a fork's pull request; `checks.yml` runs for it. | A fork gets no secret: its plan would only fail. |
| `bin/environments` is plain bash (no jq). | It runs on the runner before the image exists. |

Checked here: actionlint; the scripts with fake `podman`, `buildah`, `docker`, `gh` and `tofu` and a real git
repository (`tests/bin/`); the image built with docker, and `bin/check` and `bin/test` run in it through
`bin/in-image`. Not checked: any run on GitHub (SQ-97).

## 2026-12-08: one version per tool, in two files that a test compares (SQ-91, branch `refactor`)

After the owner's decision (below: CI without mise), `mise.toml` and the `Dockerfile` each pin the tools.

| Decision | Why |
|---|---|
| The check is a pytest case (`tests/test_versions.py`), not a hook that calls mise. | It runs wherever the tests run, in the image too. A difference names the tool and both values; a tool in only one file fails as well. |
| The image now holds everything CI's steps need: OpenTofu, sops, age, jq, uv, Python with the dependencies of `uv.lock`, shellcheck, actionlint, hadolint. jq is no longer Debian's. | The owner: one simple Dockerfile is the CI toolchain. Each is pinned to mise.toml's version. |
| shellcheck and age have no checksum file upstream: their SHA-256 is an `ARG` in the Dockerfile, changed with the version. The others are checked against the release's own checksum file, as OpenTofu and sops were. | Every download is verified. |
| linux/amd64 only; the `TARGETARCH` argument is gone. | Nine tools with nine naming schemes per architecture is not simple. An ARM machine runs the image emulated, or uses mise. |
| The Python environment is at `/opt/venv`, the package installed editable from `/repo`, where the checkout is mounted; `UV_NO_SYNC` and `UV_OFFLINE` make `uv run x` run x as installed. | The scripts say `uv run …` on a machine and in the image alike, and the image needs no network for Python at run time. |
| `pre-commit` stays a mise tool only. | CI runs the checks through a script (SQ-92). |
| The same test compares the provider version of every root and module with the one `sonar-iac folders` writes. | That version was in 15 files with nothing to compare them. |

Built with docker here (buildah is not installed): 689 MB; `uv run pytest` passes in it without mise.

## 2026-12-08: `reset` (SQ-95, branch `refactor`)

| Decision | Why |
|---|---|
| The command is `sonar-iac-bootstrap reset [ENV]` (`mise run bootstrap:reset`); the `bin/` script is `bin/tofu-state <env>`, which prints the number of resources in the state. `reset` runs it and refuses on more than 0. | The owner's rule: the state is read only through a `bin/` script, and Python runs no OpenTofu. The script is useful on its own and stays when the bootstrap is deleted. |
| The data go back to the starter by deleting every team folder and object file and running the generators again, not through git. | It works whether or not the generated files were committed, and needs no git. A test compares the result with the committed starter (`git status` clean). |
| `base.tfvars.json` and `main/terraform.auto.tfvars.json` are restored from a copy `generate-config` makes before it first overwrites the file (`.bootstrap/main/starter/`). Without the copy, the file is kept and the command says so. | The starter's content can't be derived. A committed second copy would go stale the day a team bootstraps. |
| `main.tf` and `outputs.tf` of the root, `moved.tf`, `moved_imports.tf` and `moved_projects.tf` are not touched. | The first two equal the starter unless edited by hand; the others hold blocks a person wrote or still needs. |
| `--dry-run` lists and deletes nothing. | The command deletes hand-written data files too. |
| A reset of `main` does not reset `test`. | The owner's list is per environment; the guide says to reset both. |

## 2026-12-08: environments `main` and `test` in the tools (SQ-94, branch `refactor`)

The owner's decision is above (2026-12-08, environments `main` and `test`). How it is built:

| Decision | Why |
|---|---|
| An environment runs every `data/projects` folder when it has a `teams.tf`: `mise run folders` keeps the file in `main` and in every environment that has one. `environments/test` has one; `example` and an environment with its own folders have none. | No new setting: the file both asks for the shared data and holds it. An environment that manages only some folders (SQ-73) still works. |
| Commands on the shared data (`folders`, `issue`, `rename`, `cleanup`, `candidates`, `issue-form`) take no environment. | There is one `data/`. They already act for every environment: key patterns, `moved` blocks and `state rm` per root. |
| The bootstrap's steps take the environment as an argument (`mise run bootstrap -- all test`), the parts as `--env`. For an environment other than `main`: `fetch` reads only SonarQube, `transform` does nothing, `generate` runs only `generate-imports`. | `data/` comes from `main`'s instance; GitHub's properties only place projects in `data/`. |
| `generate-imports --env <env>` takes the addresses from `main`'s model, the lookups from the environment's raw data, the platform data from the base with the environment's file over it, and ignores `written.json`. | The environment has its own, empty state, so it adopts everything the data describes, not only `main`'s last stage. Limit: it needs `main`'s model (SQ-96). |
| `.bootstrap/<env>/` per environment (`raw/`, `derived/`, `reports/`); `.bootstrap/settings.yaml` of the testbed guide stays outside. `.reports/<env>/` was per environment already. | Each environment is another instance. Existing `.bootstrap/raw` folders must move to `.bootstrap/main/raw`. |
| Connection per environment: `SONAR_HOST_<ENV>` / `SONAR_TOKEN_<ENV>` win over the plain variables, in `bin/tofu-*`, `bin/sonar-usage` and the fetch. | CI needs nothing new (a GitHub Environment sets the plain ones); one `.mise.local.toml` holds both instances. The secrets OpenTofu writes stay per environment in `secrets.enc.json` or the GitHub Environment. |
| `environments/test` is committed with `main`'s `main.tf`, its own backend workspace and URL, and a `tofu test` of its merge. | `bin/check` validates and tests it; CI's matrix picks it up (`bin/environments`). |

## 2026-12-08: one repository layout (SQ-90, branch `refactor`)

The layout and the rule of each folder: README, [Repository layout](../README.md#repository-layout). A test
(`tests/test_layout.py`) fails when a tracked top-level entry or a `bin/` script is missing from it.

| Move or decision | Why |
|---|---|
| `.github/scripts/environments.sh`, `in-image.sh`, `sonar-usage.sh` are `bin/environments`, `bin/in-image`, `bin/sonar-usage`. | One home for scripts: `bin/` is what a machine, the image and CI all run; `.github/` keeps GitHub's own files. |
| Earlier in this run: `tools/` to `src/sonar_iac/`, the tests to `tests/` and `bootstrap/tests/`, `tools/README.md` to `docs/TOOLS.md`, the bootstrap's package to `bootstrap/src/` (SQ-85, SQ-86). | Recorded with those items. |
| `data/`, `modules/`, `environments/` stay as they are. | The OpenTofu layout is not the problem, and every relative `source` depends on it. |
| The `Dockerfile` stays at the root. | The build context is the repository, and that is where a reader looks first. |
| A README stays next to what it describes (`bootstrap/`, `environments/<env>/`); every other document is in `docs/`. | The bootstrap's guide is deleted with it; an environment's guide is read in its folder. |
| Generated files stay where their reader needs them, listed in the README with their generator; local output stays in `.reports/`, `.bootstrap/` and the environment's folder, all git-ignored. | GitHub reads the issue form from `.github/ISSUE_TEMPLATE/`, OpenTofu the folder files from the module. |
| shellcheck now covers every file in `bin/` and `bootstrap/*.sh`. | The hook's pattern left out `bin/tofu-functions.sh` and the bootstrap's scripts. |

## 2026-12-08: the bootstrap composed, and one registry of resource kinds (SQ-89, branch `refactor`)

`Converter` is gone. `Generator` (`generate/config/run.py`) builds the parts and passes each what it needs:

| Part | Holds |
|---|---|
| `Snapshot` (`lib/snapshot.py`) | The raw files and the lookups (`projects`, `gates`, `profiles` …), and the fetch time. It replaces the second `Snapshot` that `imports.py` had. |
| `Placement` | The folder of a project. The cleanup report uses the same object. |
| `Onboarding` | What is on disk, what the run adds, `force`; the choice per project (keep, wait, write) and the module names of projects that join a folder. |
| `ProjectMapper`, `PlatformMapper` | Snapshot to data. `conventions()` returns the template's creator grant with the standard groups, instead of setting a field the project mapper read later. |
| `TeamFactoring`, `PermissionSets` | The shared values of a folder; the set names. |
| `Model`, `Report` | The results. `Generated` (model, platform data, report) is what the `Writer` takes. |
| `Layout` (`hcl.py`) | The folders the renderer writes `source` paths for, from the configuration: `generate-config` no longer refuses a changed `data_dir` or `modules_dir` (SQ-87). |

| Decision | Why |
|---|---|
| A resource kind is a `Kind` in `generate/resources.py`: type, scope, name, `instances`, `exists`, `import_id`, `idempotent_create`, `importer`. `planned()` walks the registry; `lookup()`, the `match` on types and `lib/sonar_ids.py` are gone. | A new resource is one entry plus its module. |
| The registry's order is the order of `imports.tf`: kinds of one scope that follow each other are emitted object by object. | The file stays byte for byte the same, and a project's imports stay together. |
| Kinds of one resource type (three `sonarqube_setting`, three `sonarqube_permissions`, two `sonarqube_new_code_periods`) are made by one function each. | They share the lookup and the ID; `classify` finds both by type. |
| The model's schema names (`emit(path, data, "project")`) are dropped. | Nothing read them since the data became HCL. |

Byte-for-byte comparison on the testbed's snapshot (2244 projects), the commit before this one against this one:

| Run | Result |
|---|---|
| `bootstrap/try.sh` (transform, `generate-config`, `generate-imports`) | 2964 files, none differs: every data file, `base.tfvars.json`, `model.json`, `written.json`, `config.md`, `imports.tf` (13987 import), `imports.csv`. |
| Staged, offline: `--onboard none`, `"s10 acme:ledger-393"`, `s1`, `--force --onboard none`, `--force` | Against `hcl-data`: each stage's `imports.tf` and `written.json` the same; the data files differ only in the generated files' first line (SQ-86). Stage 2 prints 82 import, 22 add, as in SQ-83. |

## 2026-12-08: the tools composed from a repository, a project store and team folders (SQ-88, branch `refactor`)

| Decision | Why |
|---|---|
| `Repository(cfg)` holds a `ProjectStore` for `data/projects` and gives one per environment's own `projects/` (`stores()`); a `TeamFolder` is made from a path. | `candidates` and `approve-cleanup` read every projects folder, the other tools only `data/projects`; a team folder exists before the store knows it (`team`). |
| `projects.py` keeps the project file as a value and the pure edits (`put`, `set_tag`, `compose` …); what touches the disk beyond one file is in `repository.py`. | Short modules with one job; the bootstrap's renderer uses the pure part only. |
| An issue action is a class registered with `@action` (`issue_actions.py`); the form's dropdown and the command read the same registry. `ProjectAction` does the checks five of the six share. | A new action is one class and one test, and the form can't offer an action the command lacks. |
| `folders.update(repo)` stays a function the handlers call, not a method of `Repository`. | `folders` builds on the repository; a method would make the two modules import each other. |
| The tests of SQ-85 pass with changed imports and one helper (`tests/helpers.at`, which builds what the tools take: a `Repository`). Two calls changed with their function: `key_patterns` is `Repository.key_patterns`, `project_dirs` is `Repository.stores`. | The entry functions take the repository instead of a root path. |

## 2026-12-08: one typed configuration (SQ-87, branch `refactor`)

| Decision | Why |
|---|---|
| The file is `sonar-iac.toml` at the repository root, flat keys, committed with every key at its default. Not `[tool.sonar-iac]` in `pyproject.toml`. | It configures the repository, not the Python package, and is found without knowing the package exists. A test keeps the committed file equal to the defaults. |
| Overrides: `SONAR_IAC_<KEY>` per key, `--root` / `SONAR_IAC_ROOT`, `--config` / `SONAR_IAC_CONFIG`. `--root` and `--config` are flags of `sonar-iac` itself, before the command. | One rule for every key. The per-command `--root` flags are gone; `moved` has its own `--rules` and `--env` (they were `--config` and `--root`). |
| A command's path flags stay (`--out`, `--issue-form`, `--snapshot` …) with the configuration as default; flags that only named a folder the configuration now holds are gone (`issue-form --env-dir`, `--data-dir`; `candidates --data-dir`, `--environments-dir`; `generate-config --out`, `--env-dir`; `generate-imports --out-dir`, now `--env`). | A flag overrides the file where one run differs; a second layout is a second file. |
| `sonar_iac.config.build` makes any dataclass from a mapping and refuses an unknown key or a wrong type, naming the key and the file. The bootstrap's `Settings` (`bootstrap.yaml`) load through it; `.bootstrap/`'s layout is `Workspace`. | One mechanism. `bootstrap.yaml` was read as a dictionary: a misspelt key was ignored silently, and is an error now. |
| A YAML key without a value keeps its default. | `matched_binding_alm:` is written that way in `bootstrap.yaml`. |
| `modules_dir` is a key although the item does not list it. | The `source` of a project file and of `teams.tf` is now computed from the configured folders, so a moved `data/` still finds `modules/`. |
| `generate-config` refuses a `data_dir` or `modules_dir` that is not the default, until SQ-89. | Its renderer writes `source` paths for the default layout; SQ-89 rebuilds the renderer. |

## 2026-12-08: one package, two commands (SQ-86, branch `refactor`)

| Decision | Why |
|---|---|
| One distribution `sonar-iac` with two import packages: `src/sonar_iac` and `bootstrap/src/sonar_iac_bootstrap`. Build backend hatchling. | The bootstrap stays one folder to delete, with its package, tests, settings and tasks. uv's own backend takes one module root, so both packages would sit in `src/`. Rejected: a uv workspace member (a second `pyproject.toml`, and three more places in the root one). |
| A command is a module with a `COMMAND` (`sonar_iac.command.Command`: name, summary, arguments, run), listed in `cli.py`. Names are flat (`issue-form`, `generate-imports`). | `--help` lists every command; a new one is a module and a list entry. |
| `sonar-iac-bootstrap` has the steps `all`, `fetch`, `transform`, `generate` (they replace `bootstrap/bootstrap.sh`) and their parts (`fetch-sonarqube` … `moved`). `SETTINGS`, `ONBOARD`, `FORCE`, `NO_GITHUB` still work, each also a flag. | One entry point; `mise run bootstrap -- <step>` is unchanged for the user. |
| `tools/README.md` is now `docs/TOOLS.md`. | There is no `tools/` folder to hold it. |
| The generated files' first line names `sonar-iac folders` instead of `tools/folders.py`; the BEGIN / END markers of `moved` keep the old path. | The header names the generator. A marker is matched in files written earlier, so it must not change. |

Checked on the testbed's snapshot (2244 projects, `bootstrap/try.sh`), `hcl-data` against this commit: every generated
file the same but that first line (255 files) and one line of `config.md`; `imports.tf` byte for byte the same (13987
import, 4062 idempotent).

## 2026-12-08: environments `main` and `test`, and a bootstrap reset (owner; SQ-94, SQ-95, branch `refactor`)

Owner decisions: "ultimately there should be main and test environments, so the scripts need to work in terms of
the environment as well. For example run bootstrap for env etc, also during bootstrap phase to delete the generated
files to get back to the state for clean bootstrap."

| Decision | Consequence |
|---|---|
| `test` is a separate SonarQube instance on the same `data/` as `main`; changes go test → main. | Each environment keeps only its overrides, extra projects, backend, secrets and state. `environments/test` is a real root; `example` stays the sample. |
| `data/` is generated once, by `main`'s bootstrap. | Bootstrapping `test` only adopts what exists in its instance: `.bootstrap/test/`, `.reports/test/`, `environments/test/imports.tf`; no `data/` file. |
| Every `bin/` script, CLI command, mise task and CI job takes the environment; `main` is the default where one makes sense. | Bootstrap outputs are per environment; host and token come per environment. |
| `bootstrap reset <env>` deletes generated files only. | `main`: `data/`, `teams.tf` and `base.tfvars.json` back to the committed starter; each environment: its `imports.tf`, `.bootstrap/<env>/`, `.reports/<env>/`. Never a state or SonarQube; refuses on a non-empty state unless forced (read through a `bin/` script). |

## 2026-12-08: tests on pytest (SQ-85, branch `refactor`)

| Decision | Why |
|---|---|
| The tools' and `bin/`'s tests are in `tests/`; the bootstrap's are in `bootstrap/tests/`, not under `tests/`. | The bootstrap is deleted as one folder, its tests with it. |
| No `__init__.py` in the test folders: pytest's `importlib` import mode, mypy's `explicit_package_bases`. | Two test folders named `tests` can't both be a top-level package; a test file name must then be unique (`test_cleanup_report.py`). |
| A scenario whose steps build on each other stays one test; its refused inputs are subtests (`subtests`, pytest 9). Independent inputs are `parametrize` cases. | Each failing case is reported, and a step is not repeated as setup for the next. |
| Shared fixtures: `repo` and `platform` (`tests/conftest.py`), `snap` and `props` (`bootstrap/tests/conftest.py`, from `fakes.py`). `fakes.generate` is the one place the generator's tests build a converter. | SQ-89 changes the converter: its tests then change in one function. |

31 scripts with one `main()` each became 170 tests (27 subtests); every assertion was kept.

## 2026-12-08: CI without mise, in one image (owner; SQ-91, SQ-92, branch `refactor`)

An owner decision, recorded here because it replaces the first text of both items: "Mise should not be used in CI.
CI needs to be simple with buildah and no big outside actions aside from standard. It should use bin/ scripts that
could run in a container etc, could start up a container and run the steps etc for local development etc. Mise
remains to on machine development. There should be a dockerfile used as well, simple for ci. Tools remain on mise."

| Decision | Consequence |
|---|---|
| CI never installs or calls mise. | `ci-mise.yaml` and `jdx/mise-action` go; one Dockerfile, built with buildah, is the CI toolchain. |
| Only standard `actions/*` actions. | The issue form is parsed in Python from the event payload and the pull request is opened with git and the runner's `gh`, instead of third-party actions. |
| Every CI step is a `bin/` script. | It runs the same way on a machine (mise tasks call it) and in the image; one `bin/` entry builds the image and runs a step in a container. |
| mise stays for development on a machine. | `mise.toml` keeps its tools and tasks. SQ-91 is a check, run without mise, that its versions and the Dockerfile's match. |

## 2026-12-08: staged onboarding (SQ-83, branch `hcl-data`)

| Decision | Why |
|---|---|
| A project added to a team folder on disk keeps its own values in full, no `local.team`. | Composing it with the team would give it the team's values it lacks in SonarQube: a plan that changes the instance. `FORCE=1` factors the team again. |
| The platform counts as onboarded once `data/` holds an object file. | The starter repo ships an example `base.tfvars.json`, so the file's existence says nothing. |
| `imports.tf` covers only the objects of the last run (`written.json`). | The plan of each stage then shows exactly what it adopts. |

Testbed (restored backup, fresh fetch, new worktree):

| Run | Plan |
|---|---|
| `ONBOARD=none` | 196 import, 622 add, 0 change, 0 destroy, as `generate` printed. |
| `ONBOARD="s10 acme:ledger-393"` (a team, and a project of `s1`) | 82 import, 22 add, 6 change (project `setting`), 0 destroy, as printed. |
| `ONBOARD=s1` (the rest of `s1` joins the folder on disk) | 51 import, 15 add, 4 change (3 `setting`, 1 `tags`), 0 destroy, as printed. |
| `FORCE=1 ONBOARD=none` (rewrites the 20 onboarded projects, factors `s1`) | No changes: OpenTofu skips the 329 imports of resources in the state. |

## 2026-12-08: the HCL layout on the testbed (SQ-72, branch `hcl-data`)

Checked in a throwaway worktree at `hcl-data` (which contains `experiment`), with a local backend override, against a
freshly seeded testbed (2222 projects):

| Step | Result |
|---|---|
| `fetch`, `transform`, `generate` | `unreadable.json` `[]`; 13342 import, 4138 idempotent, 0 new; `folders --check` and `tofu fmt` clean. |
| First plan | 13342 to import, 4138 to add, 1962 to change, 0 to destroy: 1834 `tags`, 1178 `setting`, 1 template description, the same as the YAML layout's first plan. `bin/project-guard` passes. |
| Apply, then plan without `imports.tf` | No changes. |
| `project:rename` and a `project:cleanup` move to a new team `t1` | The project updated in place, its 2 grants and gate association replaced; the moved project only moves (18 moves, all no-op). Applied, then no changes. |

Not exercised: views (the instance has no applications or portfolios) and other environments.

Second run (SQ-82), on the testbed's restored backup (2244 projects, 1772 analyzed), to check the team folders:

| Step | Result |
|---|---|
| Placement | `_cleanup` 916, `_conflict` 13, `_unowned` 606; 709 projects in 121 `s<id>` folders, 120 with a `_team.tf`. |
| First plan, apply, plan | 13987 import, 4062 add, 1234 change (1233 project `setting`/`tags`, 1 template description), 0 destroy; then no changes. |
| Issue `move` of `Acme-Labs:search-913` from `s1` to `s10` | Found two bugs, fixed in SQ-82: the tag stayed `service-1`, and `concat(local.team.exclude_standard_groups, [...])` repeated the team's 3 groups. After the fix: 19 moves, 1 update (the tag), 0 destroy; applied, then no changes. |

## 2026-12-08: docs for the HCL layout (SQ-81, branch `hcl-data`)

| Decision | Why |
|---|---|
| Deleted the migrations for states applied before this layout: "Stop managing built-in project links" (its `state rm` loop moved to the bootstrap's takeover limit) and "Move profiles into `module.profile`". "Environment options" is gone with `modules/data`. | HCL setups are bootstrapped from scratch; a takeover still needs the link step. |
| `docs/AUDIT.md` follows the tools: module names, `var.gates.<m>.name`, `mise run folders`, the profiles' `state rm` address. | Its commands must run. |

## 2026-12-08: a plan that deletes or replaces a project fails (SQ-80, branch `hcl-data`)

| Decision | Why |
|---|---|
| `bin/project-guard` reads `plan.json` and exits 1, naming each `sonarqube_project` the plan deletes or replaces; `bin/tofu-plan` runs it after writing the summary. | The summary and plan files are still written for review; the failed step stops CI before apply. |
| No override flag. | A deliberate delete forgets the project first (`state rm`; since SQ-101 a `removed` block), so it never plans one; a replace has no legitimate cause here. |

## 2026-12-08: move a project between teams (SQ-79, branch `hcl-data`)

| Decision | Why |
|---|---|
| The issue form has a `move` action and a `new_team` dropdown; `update` refuses a team change. | One action per kind of change, as `rename`. |
| Root `moved` blocks go to `moved_projects.tf` of each environment whose `.tf` files have a module block with the team folder as `source` (`teams.tf` in `main`), for both folders. | Other environments call their folders by hand (SQ-73); the module names come from their files. |
| An environment that calls only the old folder gets no block; the PR note names it. | Its plan would delete the project, which `bin/project-guard` stops (not `prevent_destroy`, which goes with the module block: SQ-100): a person decides. |

## 2026-12-08: day-to-day tools on HCL (SQ-78, branch `hcl-data`)

| Decision | Why |
|---|---|
| The tools read a project file into `tools/lib/projects.Project` (references as `Ref`, `merge` / `concat` with `local.team` as `Team`) and rewrite the whole block in a fixed attribute order (`FIELDS`, shared with the generator). | One writer: issue text only ever reaches HCL as an escaped string; comments in a rewritten file are lost, as with YAML. |
| `compose` (own, team's or both) lives in `tools/lib/projects.py`; the generator and `cleanup`'s move both use it. | A moved project gets the new team's values the way a generated one does. |
| `cleanup`'s `move` writes the old team's values into the file and a root `moved` block in `environments/main/moved_projects.tf`. | A move between modules works only in the root; the old `_team.tf` no longer applies. |
| The issue form moved to `tools/issue_form.py`; `schemas/`, `tools/schemas.py`, the JSON Schema hooks, the `.vscode` / `.idea` mappings and `jsonschema` are gone. | The HCL data is checked by `tofu validate`; the tools check a request against `collect()`. |
| Checks only the schemas made moved into module validations: lower-case `user_roles` logins, `binding.repository` as `<org>/<repo>`, profile rule keys `<repository>:<rule>` and severities. Tags are not pattern-checked in the module (it normalises them); the issue tool checks them. | Every check runs at `validate` on every environment. |
| `cleanup_exempt` is a variable of `modules/project`, `gate` and `profile`, with no effect but its format check. | A module block can't carry an attribute its module doesn't declare. |
| `candidates` names gates and profiles by module name and resolves a project's gate and profiles only through `var.gates.<m>.name` / `var.profiles.<m>.name` (its own or `local.team`); `project_overrides` is gone. | What the references say is what OpenTofu uses. |
| `approve_cleanup` repoints a gate by replacing `var.gates.<old>.name` in the text of project files and `_team.tf`. | Comments stay; a word-bounded match leaves other gates alone. |
| `bootstrap/generate/profile_rules.py`, `bootstrap.sh profile-rules` and `fetch --profiles-only` are gone. | They only updated YAML setups; HCL setups are bootstrapped from scratch. |

## 2026-12-08: generated folder files kept in step (SQ-77, branch `hcl-data`)

The user chose: generated, with one way for the first generation and a simpler one for later additions.

| Decision | Why |
|---|---|
| The bootstrap writes `environments/main/main.tf` once (platform, gates, profiles, views on `local.projects`). `tools/folders.py` (`mise run folders`, `--check` in pre-commit) rewrites `environments/main/teams.tf` (a block per `data/projects` folder, `local.projects`, `local.resolved`) and each folder's `variables.tf`, `outputs.tf`, `terraform.tf`. | A new team is a whole-file rewrite of one generated file, never an edit inside `main.tf`. |
| Other environments call their folders in their own `main.tf`; `tools/folders.py` writes the files of `environments/<env>/projects/<team>/` too, no `teams.tf`. | Environments differ by whole folders (SQ-73). |
| The bootstrap writes the object files, then runs the same `all_files` on them. | One implementation of the folder files (`tools/` never imports `bootstrap/`). |
| The HCL writer moved to `tools/lib/hcl.py`, next to the reader; `bootstrap/lib/hcl.py` is gone. | The tools (SQ-78) write HCL with it too. |
| Deleting `schemas/` and its hooks moved to SQ-78. | `issue_to_project` validates against `schemas/project.schema.json` until it writes HCL; every commit keeps the checks passing. |
| `tools/schemas.py` `collect` reads the module names from the HCL data. | The issue form dropdowns list what exists. |

## 2026-12-08: import addresses from the model (SQ-76, branch `hcl-data`)

| Decision | Why |
|---|---|
| `generate/config` writes its model to `.bootstrap/derived/model.json`; `imports.py` reads it and names modules with `config/hcl.py`'s `module_names`. | Parsing the HCL back means resolving `local.team` and `merge(…)`; one naming function keeps files and addresses in step. |
| The check that `main.tf` sets no `modules/data` options is gone. | Those options are gone (SQ-73). |
| Checked by hand on a `bootstrap:try` output: every computed address is a resource of `tofu graph`. | `tofu test` with import blocks and a mock provider panics (OpenTofu 1.13.9); `validate` does not check import targets. |

## 2026-12-08: the generator writes HCL (SQ-75, branch `hcl-data`)

| Decision | Why |
|---|---|
| The converter keeps building the same model; `generate/config/hcl.py` renders it (`render`), `write.py` writes only that. | The model is what `test_config` checks; the HCL is one more step, tested on its own. |
| Module names: the slug or key through `bootstrap/lib/hcl.ident` (`[a-z0-9_]`, `_` before a digit), `_2` on a clash in a folder; teams are `team_<folder>`. | Valid labels and attributes, stable across runs. |
| A team's shared values are `local.team` in `_team.tf`; a project names each it uses: `local.team.x`, `merge(local.team.x, {…})`, `concat(local.team.x, […])`. | The precedence is in the file, readable. |
| `sof_code` / `service_id` become tags in the project file (`sof-…`, `service-…`). | `modules/project` has no such inputs; the tags are what they were for. |
| Each data folder gets `variables.tf` (gates, profiles, conventions, all `any`), `outputs.tf`, `terraform.tf` (provider source); the environment's `main.tf` and `outputs.tf` are generated. | Each folder is a module and needs the provider source; `any` keeps the folders free of the modules' types. |
| The repository commits the layout of an empty bootstrap (`data/<folder>/*.tf`, `environments/main/main.tf`). | `tofu validate` runs on it in `check`. |
| `modules/project` checks what `modules/data` checked: visibility, new-code period type, `sonar.` setting keys, one kind per key. Duplicate keys across folders are not checked. | The generator never writes a key twice; SonarQube refuses it at apply. |
| `projects_resolved` holds what the conventions made (tags, roles, permissions), not the whole project. | The rest is the project file itself. |

## 2026-12-08: modules that take references (SQ-74, branch `hcl-data`)

| Decision | Why |
|---|---|
| `modules/project` takes `conventions` (`module.platform.conventions`: permission sets, standard groups and tags, key pattern, `alm_keys`) and the roles, and applies and checks them itself. | A project file in the HCL layout calls `modules/project` directly; nothing between them may resolve. |
| `modules/data` and `modules/stack` stay until SQ-75; the stack now calls `modules/gate`, `project`, `application`, `portfolio`. | The environments are rewritten when the generator writes their `main.tf`; until then every check passes on the new modules. |
| `modules/stack/moved_layout.tf` deleted. | The branch starts from a fresh bootstrap: no older state to move. |

## 2026-12-08: environments differ by whole folders in the HCL layout (SQ-73, branch `hcl-data`)

Scope: the user chose (a) over an `overrides` variable read by every project.

| Decision | Why |
|---|---|
| An environment's `main.tf` calls the team folders it manages and may add its own (`environments/<env>/projects/<team>/`). No per-project override or exclude inside a shared folder. | Project files hold no override code; a difference is a folder the environment includes or not. Replaces `extra_projects_dirs`, `exclude_projects`, `project_overrides`. |

## 2026-12-08: bin/tofu-* for every environment, in mise and CI (SQ-70, branch `stack-inputs`)

Scope: asked for: `tofu-init`, `-check`, `-plan`, `-apply` and `tofu-functions.sh`, the same in CI (buildah) and mise,
refusing a missing argument or environment variable. Replaces `bin/plan`, `bin/apply`, `bin/functions.sh`.

| Decision | Why |
|---|---|
| `tofu-check` is everything that can fail before the backend or SonarQube: variables, secrets against the platform data, `fmt -check`, `validate`. CI runs it before `tofu-plan`. | A missing secret or a typo fails in seconds, with a message naming it, before an init against the backend. |
| The secrets check merges `secured_setting_keys` and `alm` as `base.tf` does, in `jq` (third copy after HCL and `tools/lib/platform.py`, for these two only). | The image has no Python; the plan itself only fails at the resource. |
| The backend token's name comes from `hostname` in the environment's `terraform.tf`; a `tofu login` entry counts. | Each environment may use another backend host. |
| CI builds with buildah and runs with podman (`in-image.sh`), as before. | `podman run --env NAME` passes a value by name; `buildah run` would need it in the command line. Both are on `ubuntu-latest`. |
| A manual run's `environment` input must name an existing environment (`environments.sh`). | A typo fails the run instead of planning nothing. |

## 2026-12-08: one module instance per quality profile (SQ-69, branch `stack-inputs`)

Scope: asked for. Supersedes below: the `rule_activations`, `rule_deactivations` and `profile_editors` outputs
and inputs.

| Decision | Why |
|---|---|
| `modules/profile` holds the profile, its editor grants (`"group:<name>"`, `"user:<login>"`), activations and deactivations (keyed by rule); `modules/stack` calls it per profile, as `module "project"`. | A profile's hundreds of rules sit under one address; one nested `profiles` input instead of three flattened maps. |
| `modules/data` outputs `profiles` as the files set them; the stack's type gives `editors` and `rules` their defaults. | The data module only reads and checks. |
| Existing states move with `moved:generate` (rules in `moved_rules.toml` for the rule types), not with committed `moved` blocks. | A `moved` block needs literal per-key addresses; the module cannot know the keys. |
| Removing a profile from the state takes the whole module instance (`approve_cleanup`, `AUDIT.md`). | The apply would otherwise remove grants and rules of a profile that is about to be deleted by hand. |

## 2026-12-08: rules in every quality profile are managed again (SQ-68, branch `stack-inputs`)

Scope: asked for (the user chose "every profile" and "only profile rules"). Supersedes SQ-21 for profile rules;
custom rules, gate editors and plugins stay unmanaged.

| Decision | Why |
|---|---|
| A profile file holds `rules` relative to its parent: `activate` (own and overridden rules; `severity` / `params` only where not the rule's default), `deactivate` (parent rules turned off). Inherited rules are not listed. | The pre-SQ-21 format: a child of *Sonar way* lists only its differences. |
| `modules/data` outputs `rule_activations`, `rule_deactivations` (`<profile>\|<rule>`); `modules/stack` takes them as inputs and refuses a rule in both. | As `profile_editors`. |
| Rule resources are idempotent creates in the bootstrap, not imports. | The provider has no importer for them; activating an active rule changes nothing. |
| Existing setups use `bootstrap -- profile-rules` (`fetch --profiles-only`, `generate/profile_rules.py`), which replaces only the `rules:` block in each file. | Their data files were edited since the bootstrap: `generate` would overwrite them, and a full fetch of every project is slow. |

## 2026-11-26: a shared base for the platform data (branch `stack-inputs`)

Scope: asked for: a base tfvars.json and each environment's own additions merged over it; rule 2 (maps by key,
lists replace); the bootstrap writes everything into the base; `environments/example` is the test overlay.
Supersedes below: environments not sharing platform data, the bootstrap writing `environments/main`'s file.

| Decision | Why |
|---|---|
| `environments/base.tfvars.json`, read by each root's `base.tf` (`jsondecode(file())`); the root variables default to `null` / `{}` and override it. Maps merge by key (`null` removes a key); any other variable, lists included, replaces when set. | OpenTofu loads tfvars only from the root and replaces a variable whole, so the merge is in HCL. Not a `-var-file`: it would win over the root's own file. |
| `base.tf` is the same file in both roots, not a module. | 20 lines; a module would repeat every variable as input and output. `environments/example/tests` covers the merge. |
| `tools/lib/platform.py` merges the same way (`overlay`, `MAPS`); `tools/schemas.py --env-dir` and `bootstrap/generate/imports.py` read the merged data. | The schemas and the import addresses must see what the plan sees. |
| A starter base is committed (placeholder `acme` values) until the bootstrap overwrites it. | Every root reads the file; the example's overlay needs something to overlay. |
| `modules/platform`'s `alm` attributes are `optional()`. | An entry from the base file has no `managed` until the type is applied. |

## 2026-11-25: one input per value in modules/stack, modules/project and the modules/data outputs (branch `stack-inputs`)

Scope: asked for: the stack, and `modules/project`, take separate variables instead of big objects. No state
concern (clean setup, bootstrapped). Supersedes below: the stack keeping `conventions` / `alm`.

| Decision | Why |
|---|---|
| `modules/stack` takes `permission_sets`, `standard_groups`, `standard_tags`, `project_key_pattern`, `alm_keys`, `gates`, `profiles`, `profile_editors`, `projects`, `applications`, `portfolios`. `projects` stays one map. | `projects` is data keyed by project (one module instance per key), not a bundle of values. |
| `alm_keys` is a `list(string)`, called with `keys(var.alm)`. | The stack only checks `binding.alm` against the keys; `managed` and the details are the platform's. |
| `modules/data` outputs `gates`, `profiles`, `profile_editors`, `applications`, `portfolios` (was `quality`, `views`). The one-default-gate precondition is on `gates`. | The root passes each output to the input of the same name. |
| `modules/project` takes one variable per field (was `config`). Those with a default are `nullable = false`. | A `null` from the data files (e.g. `visibility`) still means the default, as `optional()` did; covered by `null_means_default`. |

## 2026-11-25: the platform data as root variables in tfvars (branch `platform-tfvars`)

Scope: asked for: `modules/platform` takes distinct variables, not one big block; tfvars in the root module.
Supersedes in 2026-11-24 (platform data): `modules/defaults`, the overlay and its merge, `INSTANCE_SPECIFIC`,
`dump_default`, the platform checks on `var.conventions` / `var.instance`.

| Decision | Why |
|---|---|
| `modules/defaults` and `var.overlay` are gone. Each root declares one variable per platform value (`permission_sets`, `standard_groups`, `standard_tags`, `project_key_pattern`, `settings`, `multi_settings`, `field_settings`, `secured_setting_keys`, `new_code_period`, `alm`), set in its `terraform.auto.tfvars.json`. | "tfvars in the root module": the data lives where OpenTofu loads it. The cost: environments no longer share platform data; a new one starts from a copy of `main`'s file. The merge (maps per key, `null` removes) was the only reason for the module. |
| `modules/platform` takes each value as its own input, with its own validations; `standard_tags` and `project_key_pattern` are not inputs (it does not use them). | Asked for. One error names the variable at fault. |
| `secured_setting_keys` (the keys) is a new name; `secured_settings` stays the values map. | Both were `secured_settings`; the values keep their name so `TF_VAR_secured_settings`, CI and `secrets.enc.json` are unchanged. |
| The bootstrap writes the whole platform data to `environments/main/terraform.auto.tfvars.json`, the instance's URL and `sonar.auth.*` in `settings` and the GitHub details in `alm` with the rest. `tools/lib/platform.py` reads that JSON (`{}` before a bootstrap); the HCL writer is gone, `tools/lib/hcl.py` keeps the literal reader `tools/candidates.py` uses. | JSON in, JSON out: no HCL generation or parsing for the data. |
| `environments/example` commits its own `terraform.auto.tfvars.json` (in place of its HCL overlay); its `standard_groups` output is gone. | The example shows the one way platform data is set. The output only showed the merge. |

## 2026-11-24: OpenTofu in CI (branch `linear`)

Scope: asked for: a plan / apply pipeline per environment, commands in `bin/`, a Dockerfile without mise
or Python, state in Artifactory (placeholders), automatic apply on `main`, no plan CSV in CI.

| Decision | Why |
|---|---|
| `ci-mise.yaml`, next to `ci.yaml`: mise from a pinned, checksum-checked download, then `mise install opentofu sops jq`; `MISE_URL_REPLACEMENTS` for `github.com` and `api.github.com`, auto-install off. | Asked for: no actions but checkout, every mise download from a mirror. A real install contacted only those two hosts (signatures and attestations included); with auto-install on, `mise exec` installs every tool in `mise.toml`. |
| No checks job in CI: `validate.yml` is gone. | Asked for: workflows cannot use mise. The checks run locally (`bin/check`, `tools:test`). |
| The matrix is every `environments/*/` but `example`. | `example` is a sample; a new environment fails its plan until its GitHub Environments have secrets, so nothing applies by accident. |
| Plan and apply are separate steps; `bin/apply` only applies the plan `bin/plan` saved, and runs only on a push to `main`. | Asked for. The apply cannot do more than the plan in the same job showed. |
| Only the Markdown summary goes to the job summary; nothing is uploaded. | `*.tfplan` and `plan.json` hold secret values; the text plan is already in the job log. |
| The image is built with buildah in every run and run with podman, no registry. | buildah asked for; podman uses buildah's image store and passes secrets by name (`-e NAME`), not on the command line. |
| Secrets may be committed SOPS-encrypted (age) in `environments/<env>/secrets.enc.json`; `bin/plan` decrypts it to a git-ignored `secrets.auto.tfvars.json` and deletes it on exit. Only the plan decrypts: a saved plan carries its variables. | Asked for: secrets in the repository, encrypted. Not in `terraform.auto.tfvars.json`: OpenTofu can't read encrypted values and the bootstrap rewrites it. age: one key file, no cloud KMS, works on Windows. |
| The Dockerfile and CI are the source of truth for tool versions; `mise.toml` is kept in step by hand, unchecked. `jq` is Debian's. | Asked for: mise is a local convenience. |

## 2026-11-24: the platform data in modules/defaults, its resources in modules/platform (branch `linear`)

Scope: asked for, step by step: the platform data typed, environments pass what they change, its
resources apart from the content (option B, dependency outputs), one file per kind, then the data and
its merge in `modules/defaults`. Supersedes below: `platform/*.tf` read as an input by `modules/data`,
and every data check on a `modules/data` output.

| Decision | Why |
|---|---|
| `modules/defaults` holds only what instances share. An instance's own values go in its environment's overlay: `sonar.core.serverBaseURL`, `sonar.auth.*`, the secured setting keys, each GitHub integration's `url`/`app_id`/`client_id` (the key stays shared: bindings name it; a key the overlay leaves without details fails the plan). `environments/main` takes `var.overlay` from `terraform.auto.tfvars.json`, which the bootstrap writes; `bootstrap/generate/imports.py` merges it as `modules/defaults` does. | Asked for: defaults two instances can share, the specifics per environment. The rule is a key pattern (`INSTANCE_SPECIFIC` in `bootstrap/generate/config/context.py`), so the bootstrap needs no list per instance. |
| `platform/` is gone: `var.conventions`, `var.instance` and `var.alm` in `modules/defaults/variables.tf`, typed, the data as their `default` (each variable's last attribute). `modules/defaults` also takes the environment's `overlay` (conventions included), merges it (`locals.tf`) and outputs the result; the root passes it to `modules/platform` and `modules/data`. One file per kind in both modules. | `optional()` fills the defaults and a wrong shape fails at the variable; tests set the variables (no `override_module`). |
| `modules/defaults` and `modules/platform` are their own modules, called by the environment, not part of `modules/stack`. | Inside the stack, an environment resource built from the platform data that the stack `depends_on` (a test instance's groups from `standard_groups`) is a cycle. |
| The instance-wide resources (template and grants, settings, secured settings, new code period, GitHub integrations) are `modules/platform`'s (`main.tf`); the stack keeps gates, profiles, projects, views. | Asked for: platform configuration and content apart. Root `moved` blocks (`environments/main/moved_layout.tf`) chain with the stack's older ones. |
| `module "stack"` has `depends_on = [module.platform]` in the environment; `module "project"` waits for the gates and profiles. The template grants wait for `var.after` (groups an environment creates). | Asked for: fewer `depends_on`. The stack's `permission_template` and `alm_keys` inputs only carried the order once the `binding.alm` check moved to `modules/data`. No cycle: the platform data comes from `modules/defaults`, and the platform does not depend on the stack. |
| The bootstrap overwrites `variables.tf`: the committed file with each data variable's `default` set (`bootstrap/lib/hcl.py` `dump_default`, by variable name); `tools/lib/platform.py` reads it. | Asked for: all variables in one file; the bootstrap need not edit in place (it is deleted after the first real apply). `type` and `validation` stay hand-written. |
| The checks of the platform data are validations of `modules/platform`'s required `var.conventions`, `var.instance` and `var.alm`, which get the merged values. | Validations run before any resource uses the value; with the merge in `modules/defaults`, they check one variable each. |
| `modules/data` outputs only what the files set (layers merged, gate and profile slugs as names) and checks the files. `modules/stack` takes `conventions` and `alm` from `module.defaults` and applies them in `projects.tf`: standard groups as the lowest layer minus excluded ones, standard tags, permission sets into permissions (minus what SonarQube never lists); the checks that need them (key pattern, set and standard group names, `binding.alm`) are validations of `var.projects`. `projects_resolved` is `module.stack.projects_resolved`. | Asked for: the defaults applied at the stack level, the data only the values that differ. Supersedes the resolution in `modules/data`. The definition stays in `modules/defaults`, since `modules/platform` needs it too and the stack waits for the platform. Ordering still comes from `depends_on`, not from looking names up through resources. |
| The data files live in one folder, `data/`: `quality_gates/`, `quality_profiles/`, `applications/`, `portfolios/`, `projects/` (was `config/<kind>/` and `projects/` at the root). Environment-only projects stay in `environments/<env>/projects/`. | Asked for: one place for the data, flat (no `data/config/`). |
| `environments/example`, committed, shows every environment option once (overlay incl. conventions, extra projects, an override, custom resources with `after` and module outputs); `bin/check` validates it. | Asked for, in place of a testbed-only `environments/test`. Generic (no instance, no data keys from `data/`): the override names its own extra project. |

## 2026-11-24: linear modules/stack (branch `linear`)

Scope: "do the changes" after the layout proposal; the open choices were not answered.

| Decision | Why |
|---|---|
| `platform/*.tf` stays HCL, read as an input (`module "platform_data"`), not moved to `config/platform.yaml`. | The user asked for more native `.tf`; it keeps the bootstrap HCL writer and the tools as they are. YAML stays an option. |
| `modules/platform`, `project-factory` and `views` merged into `modules/stack`, one file per stage; `modules/project` kept. | One module reads, resolves and creates top to bottom; resource references replace the outputs passed between modules. A `for_each` module per project is the idiomatic grouping. |
| Reading and resolving moved to `modules/data` (no provider, no resources), a sibling of `modules/stack` called from the environment; the stack creates resources only. | Asked for, to decouple the stack from the files. A sibling, not a child, so another source can replace it. |
| Option B: `modules/data` split into one file per domain (`platform`, `quality`, `projects`, `views`), each with its outputs and checks; the stack takes one typed variable per domain instead of one `any` object. | Asked for (over separate data modules, which would chain outputs through every environment root). Types catch a wrong shape at the stack's input; extra attributes such as a project's `team` are dropped by the conversion. |
| `modules/data` calls `platform/` itself; its tests replace it with `override_module`. | The environment root has two modules; tests need no provider and no platform files. |
| Every data check is a precondition on a `modules/data` output, the GitHub integration check included. | The stack depends on those outputs, so a bad value stops the plan before any resource is evaluated. |
| Edition handling removed (`edition`, `features`, the `check`, `bindings_enabled`). | Asked for. Bootstrap fetches no applications, portfolios or bindings on an edition without them, so generated data still fits. |
| Schema-duplicate checks and multi-environment options kept. | Not decided by the user; both can go later. |
| `environments/main/moved.tf` (the older root-to-stack moves) deleted; `modules/stack/moved_layout.tf` moves the merged modules. | Chaining a root move into a module that no longer exists is not supported. A state from before the stack needs the old file's moves first. |

## 2026-11-23: backlog run (SQ-44 to SQ-52)

Scope: "all backlog items". SQ-52 was decided by the user (build the key-only mode).

| Decision | Why |
|---|---|
| SQ-52: `{ managed = false }` marks a key-only integration; the variable's validation refuses a mix of key-only and `url` / `app_id` / `client_id`. | One explicit flag reads better than "all attributes empty", and a half-filled entry is a mistake either way. |
| SQ-52: bootstrap `manage_alm: false` now writes key-only integrations and the bindings (before: neither). `add_matched_bindings` no longer needs `manage_alm`. | Bindings are importable and carry no secrets; only the integration needed holding back. |
| SQ-48: only a 404 whose text has "is not bound" means no binding; every other error, including a 404 "not found", goes to `unreadable_bindings.json` and stops `generate`. | Checked on SonarQube 26.11: both cases are 404, only the message differs. |
| SQ-50: "still in the configuration" is the union of the old test (non-delete changes) and the plan JSON `configuration`. | The old test covers plans without `configuration` (the tests' minimal plans); a real plan always has it. |
| SQ-49: `sonarqube_alm_github` force-new includes `client_secret` and `private_key`. Docs that said a secret change updates in place were corrected. | Provider 0.16.30 marks every attribute but `webhook_secret` ForceNew. |
| SQ-44: the issue sync logic is a tool (`tools/cleanup_issues.py`) that writes actions JSON; the workflow only runs `gh` on it. The SonarQube read is a shell script (`curl`, GET only). | Logic stays testable offline; tools still never call SonarQube or GitHub. |
| SQ-44: a manual run defaults to `dry_run`; the weekly run syncs. | The first run on a real repository should be looked at before it opens issues. |
| SQ-45 / SQ-46: one tool (`tools/approve_cleanup.py`) for every kind, gate merge included. Gates and profiles are re-checked against the current files; projects are not (their evidence needs SonarQube). | One label, one workflow; a stale issue must not delete a gate that is used again. |
| SQ-44 and SQ-45 stay open as *waiting*: built, but their "done when" is a run on GitHub, which only the user can do. SQ-46 is deleted: its checks are offline. | Honest status without blocking the merge. |

## 2026-11-22: backlog run (SQ-47)

Scope: "every backlog item that is not about GitHub".

| Decision | Why |
|---|---|
| Only SQ-47 done. SQ-44 (cleanup scan workflow), SQ-45 (`approved-cleanup` → PR), SQ-46 (gate-merge PR) left open. | All three are GitHub Actions workflows run on GitHub. SQ-45 and SQ-46 are also blocked by SQ-44. |
| Built-in link types are matched on the lower-cased name: `homepage`, `ci`, `issue`, `scm`, `scm_dev`. | SonarQube derives a link's type from its lower-cased name. `scm-dev`, `homepage2`, `my ci` stay custom and allowed. |
| Refused twice: in the schema (`links.propertyNames`) and in a `sonarqube_project_links` precondition. | The schema catches it in the editor and in `check`. The precondition catches files that never went through `check` (no pre-commit, a plan run by hand) before anything is applied. |
| Schema uses one `[Xx]` class per letter, built from `BUILT_IN_LINK_TYPES` in `tools/schemas.py`. | JSON Schema has no case-insensitive flag. One list of types serves the schema and the bootstrap. |
| A precondition, not a variable validation. | It only checks the links that are actually planned. This matches the existing upper-case-login check. |
| Migration is documented (README *Stop managing built-in project links*), not scripted. | Tools never run OpenTofu. The `plan` → `jq` → `state rm` pipeline is three lines, and a printing tool would add a module for one use. |
| Bootstrap drops built-in links from the project files. They are then absent from `imports.tf` too and appear under "Not managed" in `config.md`. | Imports are computed from the generated files, so one filter in `generate/config/projects.py` covers both. |
| No `[[forget]]` rule in `moved_rules.toml` for built-in links. | `removed {}` takes a whole resource address. `sonarqube_project_links.this` stays in the configuration for custom links, so `moved:generate` cannot forget single links. Takeovers use the README migration instead (said in bootstrap README). |
| Removed links stay in SonarQube. | `api/project_links/delete` refuses these types. The scanner keeps them current through `sonar.links.*`. |
