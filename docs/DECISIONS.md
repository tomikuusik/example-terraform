# Decisions

The log: who decided what and when, what was tried, what was rejected. Newest first; "Owner" marks a decision of the owner, every
other one an agent made without asking. Each names its item (`git log --grep SQ-n`). How the parts work together, and why, is in
[DESIGN.md](../DESIGN.md).

Only what is in force is here. The 57 sections about older layouts were deleted by SQ-220: `git show 1f18edb:docs/DECISIONS.md`.

## 2026-12-23: access in tiers, changed only in the code (SQ-222, owner)

| Decision | Why |
|---|---|
| Owner: `access` gives groups a tier: `viewers`, `developers`, `security`, `ci`. `permissions` adds to it. | A standard for every team, with room for an exception. |
| Owner: the access of a group ends when it leaves the data. It replaces the decision of SQ-214. | All changes follow the code. The price: a project file that goes, or an environment that stops managing a team, takes the access away too. |
| Owner: nobody but OpenTofu changes a project. No tier has `admin`, and `modules/project` refuses it as `teams/_schema` did. | Each tier was tried on the testbed, SonarQube 26.11: gate, tags, setting, permissions and webhooks of the project were all refused. |
| The tiers are a table in `modules/project/access.tf`, an exception from "`modules/` has no values". Rejected: in `platform/`. | The data and the HCL of a team share one definition, and no call has to pass it. |
| Rejected: a script that applies the permission templates again. | Tried: it takes every permission of a project away until the next apply, and no plan shows it. It is right once, for the projects that exist. |
| An environment that applied the older module applies this one once before a group is taken out. | Tried: OpenTofu keeps `destroy = false` in the state, so a group that goes in the same apply is only forgotten. |
| The access of a project is replaced when its visibility changes (`replace_triggered_by`). | Found by a review, tried on the testbed: SonarQube refused to take `user` away on a project that had become public, and gave it to the CI group on one that had become private. |
| The user of OpenTofu needs *Administer* on every project too. | Tried with a second administrator: *Administer System* and *Browse* alone got 403 for tags and webhooks. |
| On a public project the module leaves out `user` and `codeviewer`. | Else a team default with tiers would come back in every plan. |
| Owner (SQ-221): `teams/_schema` refuses a group name with fewer than 3 characters. Rejected: only naming the limit in the guide. | One such name in one file stopped every later plan of the environment, and the message of SonarQube does not name the cause. |

## 2026-12-23: one write-up of the design, and every doc against the code (SQ-220, owner asked for both)

Five agents compared the docs with the code, the source of the provider and the references; the claims with the most weight were
then tried on the testbed.

| Decision | Why |
|---|---|
| `DESIGN.md` is at the root and part of the clean copy. The section *Explanation* of `README.md` is gone. | Whoever takes the copy has to understand it. In `docs/` it would not be copied. The Backstage site has only `README.md` and `docs/`, so it is not there. |
| The design of the bootstrap is in `bootstrap/README.md`. | It is deleted with the folder. |
| This file holds only what is in force. | 57 of 74 sections described layouts that are gone, and rows contradicted the code. What still holds of them is in the last section. Git has the rest. |
| The docs do not name the branch `onboarding-example`. | It missed 44 commits. The branch itself is untouched. |
| Reasons in `DESIGN.md` that nobody had recorded, inferred from the code and the references: `backend "remote"` and not `cloud`, no `prefix`; secrets after the checks; no JSON Schema beyond SQ-205; `check` and not a postcondition; templates, settings and integrations are deleted; the badge token is not read; a map in `modules/platform`; no workspaces. | Written as reasons of the design. Correct them when they are not yours. |
| Tried on the testbed, SonarQube 26.11: a gate renamed with `moved` keeps its projects; a new child profile without its parent stays half made, and the next apply fails; `permissions` on a public project come back in every plan; a link named `homepage` cannot be deleted; a deleted project with a gate stops the plan until `state rm`; an unreadable new project needs `untaint`; `{}` brings back what the parent has; a group name of two characters in `permissions` stops every plan. | They are in the guides now. |
| Not tried on an instance, only read in the source or run against a stand-in: a replaced GitHub integration takes its bindings with it; a failed update of a secret counts as done; the split of the root module; three `sonar.auth.*` keys that API v1 refuses; a provider error that prints a secret. | The testbed has no GitHub integration. |
| `state rm` keeps no backup with a remote backend, so the guides save the state first. | Run against a fake of the backend, and read in the source of OpenTofu 1.13.9. The page of OpenTofu says otherwise. |

## 2026-12-23: the bootstrap is a project of its own, and four items closed (SQ-115, SQ-118, owner)

| Decision | Why |
|---|---|
| `bootstrap/` has its own `pyproject.toml`, `uv.lock` and `.python-version`. | To delete it is to delete the folder, its task and what the docs say about it. The price is a second lock file. Rejected: a uv workspace, whose one lock file and test paths name the bootstrap. |
| ruff also selects `B`, `E` and `UP`, without `E501`. | 35 lines are longer than 160, mostly tables of test cases. |
| Owner, closed without a change: SQ-53 (a new profile that inherits from a new one), SQ-192 (a rule taken out of `deactivate`). | `README.md` names both, with what to do. For SQ-53 it said "apply again", which fails; corrected by SQ-220. |
| Owner, closed without a change: SQ-163 (an offline test of the `import` blocks), SQ-151 (automatic updates of the pinned versions). | A test of that size for blocks that rarely change. The versions are updated by hand. |

## 2026-12-22: a review against the reference of OpenTofu and the provider (SQ-218, owner)

Three agents compared the code with the documentation; each proposal below was tried before the owner chose.

| Decision | Why |
|---|---|
| A quality profile ignores a new name, and `prevent_destroy` is gone. | `destroy = false` turns a replacement into forget and create. Tried: a profile renamed in SonarQube was forgotten and a second one created. |
| `moved` for a changed project key and a renamed profile. | Tried with the root module on the testbed: the project keeps its settings, no rule is applied again. The grants of editors still need `state rm`: the provider reads them by the old name. |
| `enabled` in place of `count`. | OpenTofu's own form for an optional resource. It moves the state from `[0]` by itself, and forgets with `destroy = false`. |
| `teams/` compares the attributes; the variable `raw` of `teams/_schema` is gone. | A variable of type `any` must not be read into, says the reference. It also let TFLint's check for unused declarations come back. |
| CI pushes a state that the backend refused, with `-lock=false`, and never writes the lock file. | Tried against a fake of the `remote` backend: OpenTofu leaves `errored.tfstate`, which went with the job, and keeps the workspace locked, so a push that takes the lock fails (corrected by SQ-220). Without an entry in the lock file, `tofu init` took what the registry delivered and wrote the entry itself. |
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
| Owner: a webhook or link that leaves a project file is deleted; the new code definition stays. Permissions stayed too, until SQ-222. | An old webhook must not go on sending. |
| Owner: a gate exception ends with the next apply. Rejected: a nightly apply. | It would also undo changes of the UI unseen. |
| After its day an exception names the own or the default gate. | A gate that is only taken away stays in SonarQube. |
| `admin` is not a permission of a project file. | A team owns its files: it could give itself the project, delete it or change its gate. |
| `like` is in a file of its own, one step deep. | So it works when the gates are written in HCL. A gate like a gate with a `like` would lose conditions, so it is refused. |
| The bootstrap writes `null` for a team default that a project does not have, and keeps `webhooks`, `links`, `access`, `permissions` and `new_code_days` of a file, which it does not read. | Without it, the default would change a gate or make a private project public, and a new run would delete the webhooks. |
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
| SQ-205: `unknown_attributes` compares the names in the data with a list, in the plan of `platform/` and `teams/`. A project is compared with what the schema gives back (SQ-218). | It runs offline and in every plan. An attribute that a module gets and the list lacks is refused at once. One that a module loses must be taken off the list by hand. |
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
| An application and a portfolio are forgotten when they leave the data. The visibility of a portfolio is set at creation only. | With `managed`, moving a listed project to another team deleted them in prod. The price: delete one in the UI. The provider replaces a portfolio to change its visibility, which fails while the old one is there. |
| Test before prod for later changes is the run by hand of CI, not a second job. | It exists. The owner's matrix stays. |
| `moves` is a filter, plan JSON in and HCL out. The old one had a rules file, markers in the target file, a report and import blocks. | The imports are there already (`imports.tf`), and a shell redirect writes the file. |
| `moves` forgets by default what has no partner and is not declared. The old one stopped, unless `--forget-unmatched`. | Forgetting never deletes. What stays a deletion is listed. |
| A project with settings of its own, a gate made with `copy_from` and an integration with other secrets are not moved but forgotten. | A move made the next apply reset every setting of the project, or replace the gate and the integration. Found by a review with the real provider and a fake API. |
| The rules of quality profiles are not moved. | On the testbed a moved rule was replaced, because the `terraform_data` beside it is new: 12 to destroy. Forgotten and applied again: 0. |

Tried on the testbed, 127 gates, 7 templates, 1 profile and 5 projects under other addresses, with a link and a gate that
the code does not have: 151 to destroy without the blocks; with them 0 to destroy, 15 forgotten, and after the apply no changes.

## 2026-12-22: the bootstrap reads GitHub again (SQ-201, owner)

| Decision | Why |
|---|---|
| Owner: a small version of the old fetch, which keeps every custom property of a repository. Rejected: all of the old one (tags, suggested bindings, `_conflict`, the cleanup CSV), and none. | The match sorts projects into teams without hand work. |
| `teams/generated/github.json` holds every property of every repository read, as GitHub returns it, and the repository of each project. They are not an attribute of the project file. A later run drops only the entry of a project that is now bound elsewhere. | A value is a string, a list or null. The type of `teams/_schema` needs one type for all of them, and `modules/project` would need a variable that nothing uses. |
| A key counts only when the organization fits too. A repository of the same name elsewhere is a candidate in the file. | The old patterns gave `acme:billing` the repository `other/billing` and its team, without a warning. |
| A `service_id` that a folder name cannot hold is listed, not changed to fit. | The old rule put `4.2` and `4-2` into one folder. |
| `requests` with the read-only session, no `gh`. The property `service_id` is a constant, the organizations are an option. | One client refuses every write. No settings file for one value. |

## 2026-12-22: Dockerfile, tofu scripts and an example CI (SQ-199, SQ-200, owner)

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

| Decision | Why |
|---|---|
| Owner: `data/` is gone. `data/platform` is `platform/`, `data/projects` is `teams/` itself, `data/schema/projects` is `teams/_schema/`, `data/README.md` is `teams/README.md`. | Once the teams had their own folder, `data/` was one more level without a job. |
| Owner: `platform/` stays shared by every environment. Rejected: the platform values in each root module. | Test and prod would hold two copies that drift apart, and `scripts/check teams` could not look up a gate or profile name. |
| `platform/` keeps the JSON loaders; HCL is written in their place. | The bootstrap writes JSON only. |

## 2026-12-22: one folder per team (SQ-194, owner)

| Decision | Why |
|---|---|
| Owner: a team's definitions are in `teams/<team>/`: values in `data/`, and a folder of code `<project>/` for a project that needs more. | "I want all the definitions to live closeby but I agree that the data itself should be separate." Rejected: code inside `data/`, which would no longer mean values only. |
| Owner: `teams/<team>/<project>/` may hold resources of its project. Root modules still have none. | Permissions, links and webhooks need no extra module for one user. |
| Each root module calls the project folders in `teams.tf` and lists their keys in `team_projects`; a precondition in `outputs.tf` refuses a key that the data has too. | OpenTofu cannot find modules by itself, and an explicit call lets test have a project before prod. |
| Projects without an owner are in `teams/unowned`, projects to delete in `teams/cleanup` (SQ-195, owner asked for both). They are ordinary team folders without a leading `_`. | `teams/` skips a name with `_`. The team tag and portfolio list them in SonarQube without new code. |
| Not done: Terragrunt, a state per team. | One state per environment stands; a project folder can become a root module of its own when a team needs its own token. |

## 2026-12-22: onboarding by hand (SQ-191, SQ-193)

| Decision | Why |
|---|---|
| The guide is `teams/README.md`. Its worked example was the branch `onboarding-example`; the docs do not name it any more (SQ-220). | The repository's own data stays empty for the bootstrap. The branch missed 44 commits, and a second copy of the guide goes stale again. |
| Owner: "project as its own module" means that someone calls the modules directly, for finer control (SQ-193). Its place is `teams/<team>/<project>/` (SQ-194). | `data/` holds no resources and `modules/` no values. |

## 2026-12-22: one variable per value in every module (SQ-190, owner)

| Decision | Why |
|---|---|
| Owner: `modules/project`, `modules/application` and `modules/portfolio` take one variable per attribute, not one object. Rejected: one object. | "The modules should not take in a data variable but all the needed variables individually." The price: a new attribute also touches the module call of every root module. |
| `tests/test_schema.py` checks that every root module passes each variable from the attribute of the same name. | A dropped or crossed attribute passes every other check. |

## 2026-12-22: after the ponytail audits and the design review (WS-177, owner)

Three more independent reviews. The owner chose between the options of four findings.

| Decision | Why |
|---|---|
| Owner: team folders stay Terraform modules, as the brief has them. Rejected: plain folders of JSON files found with `fileset`, which the reviewer prototyped with identical output. | The brief. Consequence: a team's `.tf` files are code that every environment loads, so `CODEOWNERS` gives a team only its `generated/` folder. |
| Owner: a project, its gate and profile associations, its binding and a quality profile are forgotten when they leave the data (`lifecycle { destroy = false }`). | Removing a project is a reviewed plan (`8 to forget`) and no `tofu state rm` per environment. Proven on the testbed: the project kept its gate and six profiles, and came back as an import. OpenTofu-only syntax; TFLint accepts it. |
| Removing `gate`, a language of `profiles` or the binding from a project leaves it as it is in SonarQube. | The price of forgetting; it is the brief's "absent means not managed". The guides say to name another gate or profile to move a project. |
| Owner: an environment is one root module with one state, `environments/<env>`, "at first". Rejected: two states, platform and projects, as the brief has them (built, then replaced). | "Under environments/test I don't like multiple roots, there should be 1 and one state at first." One plan shows everything and one apply orders a new gate before the project that uses it. The price is that every plan reads every project. |
| `module.project` has `depends_on = [module.platform, module.quality_profiles]` in the root module. | A project names its gate and profiles by name, so OpenTofu sees no dependency. |
| The modules stay apart (`platform`, `quality_profiles`, `project`, `application`, `portfolio`) and the adopt file is one list per kind. | A later split into several root modules is then a move of module calls and a copy of the state ([Split the root module](../DESIGN.md#split-the-root-module)). |
| Owner: `brief-layout` stays a standalone branch for now; nothing merges into `main` (SQ-98 holds the merge). | Reviewed and approved; the merge waits on the owner's word. |
| Owner (WS-178): OpenTofu manages which rules a quality profile activates and deactivates, by inheritance depth. | The owner chose it over leaving rules in the UI. Applied in any order, the first apply failed on 2 deactivations and removed 3 activations in 2 grandchild profiles, and the second plan showed `No changes`. |
| `modules/quality_profiles` owns the profiles, their editors and their rules; `modules/platform` keeps gates, templates, settings and integrations. | Rules need the profile's server key, a reference inside one module. |
| Depths 0 to 4 are written out in `modules/quality_profiles/rules.tf`, one nested module `modules/rules` per profile; a deeper chain or a loop fails the plan. | OpenTofu has no recursion. One module instance per profile lets every rule of the profile name the same `terraform_data` in `replace_triggered_by`, which takes no `each.value`. |
| A profile's rules are replaced when the hash of its ancestors' rules changes. | Proven on the testbed: without it, a severity change in a depth-0 profile left its child and grandchild as SonarQube's cascade made them. With it the export equalled the data. The price is a moment without the rule in the child during the apply. |
| The bootstrap writes a severity or a param where it differs from what the profile would inherit (the parent's value, else the rule's default), not where it differs from the rule's default. | Found by the same test: SonarQube activates a rule without a severity at the parent's severity, so `{}` for "back to the default" silently became the parent's value on the next re-apply (4 rules on the testbed). 17 of 562 activations gained an explicit value. |
| Rule resources are destroyed normally, not forgotten. | A rule that leaves `activate` must be switched off. Consequence: retiring a profile switches its rules off. |
| Owner: the rule "no comments in code files" and `tests/test_no_comments.py` are gone. A comment says why where the code cannot. | 204 lines of hand-written lexers that failed on every new file type, and the reason for a provider workaround was far from its line. |

## 2026-12-21: the layout of the architecture brief (WS-177, owner)

| Decision | Why |
|---|---|
| Owner: the repository follows the architecture brief: `git show 79dd04b:docs/work/WS-177/brief.md`. Values and `modules/` are apart, and the root module joins them. `scripts/`, `bootstrap/`, `tests/` and `docs/` stay next to them. | Asked for in the run of 2026-12-21. |
| Owner: `modules/project` is singular, called with `for_each`. Only `environments/test` is built; prod has a guide (`environments/README.md`). | The brief left the module shape open. |
| Owner: the only tool is the bootstrap. Gone: the issue form, cleanup, promote, rename, the plan CSV, SOPS. | "Overhaul all the tools to be simpler." |
| OpenTofu stays, with Terraform conventions (`terraform.tf`, `providers.tf`, `backend.tf`, `variables.tf`, `outputs.tf`). | The brief says Terraform; the repository, its lock files and its tests run OpenTofu 1.13. |
| Project keys stay as they are in SonarQube. `teams/` refuses a key in two team folders. | The brief left the key format open. A renamed key breaks every scanner configuration. |
| A project file holds its `key`; the file name is free. | SonarQube keys often hold `:`, which a file name cannot hold on Windows. |
| The platform data is JSON in `platform/generated/`, read by one-line `.tf` loaders. The brief shows `.tf` value files. | The bootstrap writes JSON with the standard library; an HCL writer with `tofu fmt` alignment and escaping was 400 lines. JSON values are inert, the brief's own reason for the project files. |
| `teams.tf` holds the team registry, apart from `main.tf`. | The bootstrap rewrites the registry when it adds a team folder; the aggregation logic stays hand-written. |
| Reference checks are in `teams/` (output preconditions), not a data source per project. | A typo in a gate or profile name fails offline; a data source per project is one more API read per project per plan. |
| `alm` and `repo` are optional, both or neither. The brief marks them required. | An instance has projects without a binding. |
| Imports are static `import` blocks with `for_each` over `var.adopt`, the per-environment list of what exists (`adopt.auto.tfvars.json`). No generated `imports.tf`. | The bootstrap needs no knowledge of resource addresses, and prod and test import from the same blocks. |
| Only gates, profiles, permission templates, portfolios, projects and applications are imported. | The rest is re-applied with the same values; fewer import ID formats to keep right. |
| The bootstrap stops when `MISE_ENV` is set and differs from `--env`. | The audit: nothing else ties the connection in use to the adopt files that are written, and after a clone prod's token works on test. |
| `tests/test_schema.py` keeps the project type of the schema and of `modules/project` the same. | The type is written twice, as the brief's layout asks, and a type conversion drops an attribute that only one has without an error. |
| The bootstrap does not write `sonar.auth.*` settings to the data, except the keys of the secured ones; it lists the others under `Left as is`. | A second audit: sign-in endpoints and app IDs differ per environment, and in the shared data prod's first plan would set test's. Unmanaged is the safe side; an environment that wants one managed states it in its root module. |
| `scripts/check teams` plans `teams/`. | Two reviewers showed that `tofu validate` does not run output preconditions, so an unknown gate or a key in two teams passed the checks unless a root test happened to load the real data. |
| `CODEOWNERS` has example handles and no team lines. | The brief's ownership table; the real handles are the owner's. |
| No permission template per team. The brief has one per team, matched by key prefix. | Project keys stay as they are, so no prefix names a team. `permission_templates.json` takes a template with a `project_key_pattern` when a team's keys do share one. |
| The modules ask for the provider `>= 0.16.30`; the root modules pin `= 0.16.30`. | The Terraform convention: a module states a minimum, the root and its lock file fix the version. |

## 2026-12-14: the HashiCorp style guide (SQ-186, owner)

| Decision | Why |
|---|---|
| Owner: the `.tf` files follow https://developer.hashicorp.com/terraform/language/style, generated files included. | Asked for: "Bring it to accordance with the style guide." |
| `backend.tf` per root; `terraform.tf` is now the same in every root and joins the same-root check. | The guide's file names. |
| `nullable` goes after `sensitive` in a variable. | The guide does not place it. |
| `tests/test_tf_style.py` enforces what `tofu fmt` and TFLint do not (order, placement). TFLint runs with one rule off (`.tflint.hcl`). | The guide recommends a linter; none of its rules checks block or argument order. |
| No `README.md` per module. | The guide asks for one per repository; the modules are described in the root `README.md` (one home per rule). |

## 2026-12-14: no mise tasks for scripts (SQ-185, owner)

| Decision | Why |
|---|---|
| Owner: no mise task wraps a script; the docs name the scripts. The bootstrap task stays. | The owner runs the scripts directly. `.mise.local.toml` then needs an activated mise shell or `mise exec --`. |

## 2026-12-10: back in Backstage, docs staying put (SQ-183, owner)

| Decision | Why |
|---|---|
| Owner: the repository is in the owner's Backstage again (`catalog-info.yaml`, `mkdocs.yml`), and the docs stay next to the code, as SQ-169 left them. | The owner wants the docs and the diagrams in Backstage without moving them. |
| The site is `README.md` (copied to `docs/index.md` by Backstage's build) and the pages of `docs/`; `bootstrap/README.md` and the environment READMEs are not in it (owner). | MkDocs reads only `docs/`; inlining or moving them was offered and declined. |
| No `mkdocs` dependency and no check that builds the site: one test checks that every page of `mkdocs.yml` exists. | Backstage builds the site; the link test of SQ-169 already checks every link in the repository. |


## Before 2026-12-10, still in force

| Decision | Why |
|---|---|
| Owner, 2026-12-09: test before prod; the environments are `test` and `prod`, the git branch is `main` (SQ-165). No report of the differences between them. | The owner tries the solution on test first. The first plan of prod shows any difference. |
| Owner, 2026-12-09: nothing in this repository targets the owner's real prod; the owner copies the changes into another repository (SQ-165). `./export` makes that copy (SQ-197, owner, 2026-12-22): `git archive` with `export-ignore`, and lines marked `dev-only` that it deletes. Rejected: a list of `rm` commands, a separate clean branch, a second set of READMEs. | The setup must be usable elsewhere, clean and lean. |
| Owner, 2026-12-09: docs stay next to the code (SQ-169); a test checks every relative link and anchor. | They were better there than in a site of their own. |
| Owner, 2026-12-08: CI never calls mise, uses one image built with buildah, only `actions/*` actions, and scripts that run on a machine too (SQ-91, SQ-92). | "CI needs to be simple with buildah and no big outside actions aside from standard." |
| `mise.toml` and the `Dockerfile` both pin the tools; a pytest case compares them (SQ-91, 2026-12-08). | It runs wherever the tests run and names the tool and both versions. |
| The `Dockerfile` is at the root; a README is next to what it describes (SQ-90, 2026-12-08). | The build context is the repository. The guide of the bootstrap is deleted with it. |
| The tests of the bootstrap are in `bootstrap/tests/`. No `__init__.py`: pytest's `importlib` mode, mypy's `explicit_package_bases` (SQ-85, 2026-12-08). | The bootstrap is deleted as one folder. Two folders named `tests` cannot both be a top-level package. |
| A gate or profile with `/` in its name is managed, but a project that names it is refused (SQ-176, 2026-12-09). | Only the association breaks: provider 0.16.30 splits its ID on `/`, and the association silently leaves the state. |
| The bootstrap stops at a rule that `rules/search` lists without its activation, after a second look with `rules/show`, and at more than 10,000 rules in a profile (SQ-177, 2026-12-09). | A dropped active rule makes the first plan switch it off; an invented one is worse. Elasticsearch refuses `p*ps > 10000`. |
| Only a 404 with "is not bound" means that a project has no binding; every other error stops the bootstrap (SQ-48, 2026-11-23). | On SonarQube 26.11 both cases are 404; only the text differs. |
| `moves` pairs an old resource with a planned import too, not only with a create (SQ-172, 2026-12-09). | OpenTofu skips an import whose target is in the state after the move. |
| A `removed` block takes the address without an instance key; `moved` blocks run first (SQ-172, 2026-12-09). | OpenTofu refuses keys there, so only what is left at the address is forgotten. |
| An integration whose secrets differ is not moved (SQ-49, 2026-11-23). | Provider 0.16.30 replaces `sonarqube_alm_github` for every attribute but `webhook_secret`. |
