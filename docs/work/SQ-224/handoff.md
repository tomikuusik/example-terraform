# SQ-224: a layout with HCL modules throughout, compared with today's

State of 2026-12-24, 07:00. The owner asked for a deep analysis with pros and cons, an example in a worktree "just to test it out", and subagents that are not biased by us.

## Where things are

- **Example:** branch `hcl-example` (pushed), worktree `../iac-hcl`, from `3f96c58` on, tree clean. Its `REQUIREMENTS.md` is the neutral
  specification that both layouts meet: a platform, four teams, 8 projects, `prod` with two of the teams.
- **Today's layout with the same content:** `verA/` in the scratch folder of the session, kept until the owner has decided. If it is gone: fill `platform/` and `teams/` from `REQUIREMENTS.md`; `mobile:app` is a project folder.
- **A SonarQube of our own** for live tests is stopped and gone. Again, in about a minute: `docker run -d --rm --name sq-hcl-example -p 127.0.0.1::9000 -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true
  sonarqube:26.11.0.134175-community`, the port with `docker port`. Community has no portfolios. The testbed is stopped, as found.
- **Two reviewers,** both done: [review-team.md](review-team.md) and [review-platform.md](review-platform.md). Both prefer the HCL layout, with checks added to it. Neither was told which one is ours, but the team reviewer had project
  instructions in its context that describe a repository like today's, and said so.

## How the example works

`modules/team` takes the projects of a team as one map (one line per project) and makes the projects, their gate, profiles, access and the portfolio. The platform is plain resources, and its
outputs go to each team as `var.platform`. A gate or profile is passed as an object, so it is a real link: `gate = var.platform.quality_gates.strict`, `gate = sonarqube_qualitygate.shop`. Whatever else a team
has is a resource next to that call. `environments/<env>/main.tf` calls the teams that it manages.

## Results so far

**On a real SonarQube, both:** the first apply works, the second plan shows `No changes`.

| | Today | HCL |
|---|---|---|
| Import into an empty state | 14 to import, 43 to add, 0 to change | 34 to import, 22 to add, 3 to change (order of gate conditions, webhook secret) |

**First plan, nothing exists yet.** 34 projects per team, 5 resources each, 6 cores under heavy load from other sessions: compare CPU time, not wall time.

| Projects | Today: CPU, wall, memory | HCL: CPU, wall, memory |
|---|---|---|
| 340 | 24 s, 28 s, 249 MB | 6 s, 5 s, 156 MB |
| 1,020 | 117 s, 113 s, 366 MB | 20 s, 16 s, 263 MB |
| 2,040 | 429 s, 657 s, 544 MB | 44 s, 28 s, 442 MB |

**Plan with nothing to change, 340 projects, against a real instance:**

```text
A n=10 nothing to change: No changes. Your infrastructure matches the configuration. cpu=20.25s wall=32.02s mem=352MB
A n=10 nothing to change: No changes. Your infrastructure matches the configuration. cpu=19.79s wall=25.65s mem=369MB
B n=10 nothing to change: No changes. Your infrastructure matches the configuration. cpu=9.48s wall=16.66s mem=168MB
```

A is today's layout, B the HCL one.

**The cause is proven, and it is neither JSON nor HCL:** the number of projects behind one module call in the code. For each reference, OpenTofu goes through every instance that shares its address without
the keys (seen in stack samples of running plans). CPU time of the first plan; OpenTofu 1.13.12 is as slow as 1.13.9:

| | 340 projects | 1,020 projects |
|---|---|---|
| Today: one `module "project"` for all | 25 s | 119 s |
| Today, with one such call per team; 2,040 projects: 87 s | 17 s | 41 s |
| HCL: one call per team | 7 s | 23 s |
| HCL, with one module per project inside each team | 7 s | 26 s |
| HCL, with one call and `for_each` over the teams | 10 s | 58 s |
| Today's data, one module, `for_each` on the resources | 37 s | not measured |

So both reviewers were wrong about a module per project. The price of the speed is the team in the address: a move then needs `moved`.

**The claims of the reviewers, tried on two SonarQube of our own (26.11) on 2026-12-23:**

| Claim | Result |
|---|---|
| Today: links and webhooks exist twice after an import | True, also written in the README |
| Today: a project folder in the adopt file is ignored, and the apply fails | True; the guide has an `import` block for it |
| Today: the import plan does not show which gate a project had | True. In the HCL layout it does: `"Strict" -> "Standard"` |
| Today: `access` in one project replaces that of the team | True, but the plan shows it: 2 to destroy |
| Today: a misspelled gate in a project folder passes the plan | True |
| Today: `prod` gets `Identity Java` | True |
| Both: `admin` as a resource in a team folder passes the plan | True |
| HCL: a misspelled attribute | A warning. `acess` took the access of the auditors away |
| HCL: the same key twice in a team | Silent; TFLint names it |
| HCL: the key of another team | The plan passes, the apply fails, nothing is lost |
| HCL: a move without `moved` | The plan passes. The apply takes the access of the old team away, then fails, and so does the next one. An `import` block repaired it |
| Today: the same move | One file moved, 4 added, 1 changed, 2 destroyed, then `No changes` |
| HCL: a team without projects | The plan fails for everybody: a manual portfolio needs a project |
| HCL: a webhook or a team goes, its `import` block stays | The plan fails for everybody |
| HCL: a renamed shared gate | One line, the gate is changed in place. Today: 3 files, the gate is destroyed and created unless `moved` is written |
| HCL: a new project breaks the test of the environment, which lists all of them | True |

**Four more reviews** (quality, maintainability, elegance, documentation), each a process without the context of this session, with swapped labels: all prefer the HCL layout, with 66, 67, 93 and 88%. All
would take from today's: addresses without the team, imports for any team, the checks for duplicate keys and unknown attributes.

**What the builder found awkward in the HCL layout** (its own tests, against an imitation of the API)
- `import` blocks are allowed in the root module only and need a fixed module path: 3 to 4 per team and environment, about 200 at 60 teams. They can go after the apply.
- `depends_on = [module.platform]` on every team call: without it, projects are created without the default permission template, and no plan shows it.
- A misspelled attribute in a project (`gaet`) is a warning only, and the project gets the gate of the team. Today the plan refuses it.
- The same key twice in one team: only TFLint sees it. A project of another team: only the apply.
- A team can write any resource, `sonarqube_permissions` with `admin` included. One test searches for it; real protection is a review of the team folders.

**Research in public sources** (the report is in the transcript of the session, the main points here)
- For HCL modules: real references and order; checks of argument names; [`depends_on` is a last resort](https://opentofu.org/docs/language/meta-arguments/depends_on/).
- For data: a contributor adds no code to a plan. HashiCorp: a plan [can run arbitrary code](https://developer.hashicorp.com/terraform/cloud-docs/architectural-details/security-model) with all variables and the state.
- Both exist at scale: Google Cloud Foundation Fabric (YAML factories), the UK Ministry of Justice (module calls per namespace).
- Nobody published plan times for modules with `for_each` over 2,000 keys. The table above is our own.

## The better solution

**Two designers,** each a process without the context of this session: one saw both layouts, the reviews and the measured facts, the other only the requirements and the facts. Both arrived at the same
structure: one HCL folder per team with one shared `modules/team`, one module call per team, portfolios by tag, import blocks that are deleted after the import. Both passed their own five
experiments on an empty SonarQube at the first try.

**`hcl-example` has the best of both since `6681731`** and passed the same experiments: first apply, second plan without changes, import into an empty state (31 imported, nothing doubled), a move with
`moved`, a team that leaves, a changed rule of a parent profile. First plan: 340 projects 7 s of CPU time, 1,020 projects 21 s; the design it follows 48 s at 2,040 (today 429 s).

**What the plan still lets through there,** and how to find it: [`policy.jq`](policy.jq) reads `tofu show -json tfplan` and names a move without `moved`, a key in two teams, and `admin`, without a false alarm in
the cases tried. `tofu validate -json` counts `Object attribute is ignored`, the misspelled attribute. Neither is part of the example: the owner decides about more checks.

**A mix works:** `projects = jsondecode(file("${path.module}/projects.json"))`, or `merge()` of that with entries in HCL, gives the same plan. JSON text is also valid HCL as it is. So the bootstrap could go on writing
JSON. The price: a misspelled attribute in JSON gives not even a warning.

**Two last blind reviews** of `hcl-example` (quality with maintainability, elegance with the references): fit as the pattern for 60 teams and 2,000 projects once small faults are gone. All that was confirmed is
fixed in `f7da330` and `530a2a1`. The import templates were then tried as they are in the repository.

**Today's additional features in the HCL layout** (added by an agent of its own, then tried): 47 lines of code. Lines without tests: HCL 560, today 1,776 with the same content. Code in a module: public
projects, tags, rule parameters, deactivated rules. The rest is a resource of the provider that the README shows: new code definition, GitHub integration and binding, secured settings, editors, applications,
more portfolios, a gate until a date, a gate like another. Tried: a project public and private again, twice, with the right access each time. Found: a rule that leaves `deactivate` is switched on, also when it was
off before. Worse than today: no central list of gate exceptions with reasons, and whoever forgets `destroy = false` on such a resource gets it deleted.

**A judge** without the context of this session, with the evidence and neutral names only: the HCL layout with parts of today's, 80% sure. It would change its mind when projects move between teams all the time, when a
check of the plan in CI is not allowed, or when nearly no team has anything of its own. It noted that today's slow plan is cheap to repair, so speed does not decide.

**Not tried:** portfolios and applications (Enterprise only), a plan with changes at 2,000 real projects, SonarQube Server (`2026.x`) in place of the Community Build 26.11, and GitHub integrations.

## The search for something better, 2026-12-24

Three agents (module design; state, import and moves; checks, CI and security) and a reviewer who looked at the result twice, each a process without the context of this session, with the official
documentation of OpenTofu 1.13.9 and the source of the provider 0.16.30. All three keep the structure of `hcl-example`. Their claims about behaviour were tried on SonarQube of our own.

**Taken over** (`hcl-example`, `91b749b`):

| Before | Now |
|---|---|
| Another name for the default permission template: the apply fails, and the template has lost its administrators | The new template is made first (`create_before_destroy`) |
| A gate or profile named `C/C++`: every later plan of the environment fails, also after the name is corrected | The plan refuses it |
| `access` for the team's own groups, and the tag of another team, were taken without a word | The plan refuses both |
| A tier for `sonar-administrators` in `access`, taken out again: the group loses all access to the project, and no plan of the environment works any more. Today's layout has the same fault (SQ-225) | The plan refuses it |
| `sonarqube_group_member` in a team's folder made somebody an administrator, and the test passed | The test refuses groups and users too |
| A misspelled attribute passed all checks | `tofu validate -json` in the checks fails on any warning |
| The README did not say how to rename a key or a team, how to delete a project for good, what to do with a half-made object, or how to set the rules of a profile again | It does |

**Rejected:**

| Idea | Why |
|---|---|
| One module `teams/` with one file per team. Adding a team is then one file instead of three and two blocks | The owner decided that a team's folder stays a module. It also needs a `prod` that manages every team |
| `destroy = false` on the rules of a profile: no `removed` block when a profile leaves, and no moment without the rule. It works as described | `docs/DECISIONS.md`: a rule that leaves `activate` must be switched off. Worth a question if the owner finds the `removed` block a burden |
| `destroy = false` on shared gates | The owner decided that a gate that leaves is deleted |
| State encryption | Deferred by the owner (SQ-126) |
| A test that finds a key in two teams, or a missing `depends_on`, by a regular expression over the files | It reads text, and misses projects from JSON. `policy.jq` finds the key in the plan, by value |
| A list of the resource types that a team may use, no `provisioner`, no `is_default` | More guardrails than the owner wants: the platform team reads every change |
| Validation of project keys | SonarQube refuses the key in the apply, and nothing lasts |
| Validation of a profile's parent without `revision` | Silent, but only for somebody who shortens the type of `platform` in a team's `variables.tf` |
| A plan on a pull request | It gives the token of an administrator to code that nobody has read, and the provider has no use for a smaller token |

**Found on the way:** OpenTofu does not order the end of an old access and the start of a new one for the same group when a project changes its team (read from the apply graph; the access was kept in 9 of 9
moves). So the README asks for a `moved` block there. A `moved` block does not help any more after a failed apply; the import does, tried.

**For the CI, if the owner says yes:** `tofu init -lockfile=readonly`; the checks of the README; delete `import_*.tf` in the job before `tofu test`, which crashes with them; no secret in the job of a
pull request; `policy.jq` between plan and apply; a plan each working day with `-detailed-exitcode` shows drift. A required approval before the apply needs GitHub Enterprise in a private repository.

## Recommendation

The HCL layout, with projects from JSON allowed, and `policy.jq` in CI. Reasons: the platform team approves every change, so inert data protects against little; everything has to be imported into an empty state
anyway, so a new layout costs no move of a state now; the import shows real differences and doubles nothing; a team's own gate, profile, webhook and links are in its own folder; a third of the code. The price: a
move needs `moved`, the checks for duplicate keys and misspelled attributes move from the plan to CI, and the scripts, the bootstrap, the guides and about 210 tests around today's layout have to follow.

If today's layout stays: `create_before_destroy` on the permission templates (its README has a repair by hand), one module call per team, `access` merged per group, `import` blocks for links, webhooks and gate assignments, a default access for a new team, gates and profiles in the folder of the team.

## Next steps

1. The owner answers the question on SQ-224.
2. Then: file the work that follows, move the decision to `docs/DECISIONS.md`, close SQ-224 with this folder. Ask before the worktree `../iac-hcl` or its branch goes.

## Traps

- Commands run through `mise exec -C <this repository>` load `.mise.local.toml` with the address and token of the testbed. For another instance call the pinned `tofu` binary and set
  `TF_VAR_sonar_host`.
- A missing variable makes `tofu plan` wait for input: set `TF_INPUT=0`.
- Two kinds of names exist on the testbed already, such as `payments:billing`: check before a script creates and deletes.

## Waiting for the owner

- Answered on 2026-12-23: the platform team approves every change, also in a team's folder. How many teams want resources of their own is not known. The custom provider has resource types of its own, so the
  old state is forgotten and everything is imported into an empty one.
- OpenTofu 1.13.13 and provider 0.16.31: offered, not approved. SQ-98 (`main`) and SQ-126 (state encryption): deferred.
