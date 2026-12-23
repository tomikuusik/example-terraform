# SQ-224: a layout with HCL modules throughout, compared with today's

State of 2026-12-23, 13:20. The owner asked for a deep analysis with pros and cons, an example in a worktree "just to test it out", and subagents that are not biased by us.

## Where things are

- **Example:** branch `hcl-example` (local, not pushed), worktree `../iac-hcl`, 6 commits, `3f96c58` to `0f98f8e`, tree clean. Its `REQUIREMENTS.md` is the neutral
  specification that both layouts meet: a platform, four teams, 8 projects, `prod` with two of the teams.
- **Today's layout with the same content:** `verA/` in the scratch folder of the session. If it is gone: fill `platform/` and `teams/` from `REQUIREMENTS.md`; `mobile:app` is a project folder.
- **A SonarQube of our own** for live tests is stopped and gone. Again, in about a minute: `docker run -d --rm --name sq-hcl-example -p 127.0.0.1::9000 -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true
  sonarqube:26.11.0.134175-community`, the port with `docker port`. Community has no portfolios. The testbed is stopped, as found.
- **Two reviewers,** both done: [review-team.md](review-team.md) and [review-platform.md](review-platform.md). Both prefer the HCL layout, with checks added to it. Neither was told which one is ours, but the team reviewer had project
  instructions in its context that describe a repository like today's, and said so.

## How the example works

`modules/team` takes the projects of a team as one map (one line per project) and makes the projects, their gate, profiles, access and the portfolio. The platform is plain resources, and its
outputs go to each team as `var.platform`. A gate or profile is passed as an object, so it is a real link: `gate = var.platform.quality_gates.strict`, `gate = module.gate`. Whatever else a team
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

Today's time grows faster than the number of projects. The likely cause, not proven: `module "project"` with `for_each` over all projects, where the HCL layout has `for_each` on resources in one module
per team. To test: today's data with resources in place of a module per project. If that is it, the time says nothing about JSON or HCL.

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

## Next steps

1. Check the weightiest claims of the reviewers on a real instance: links, webhooks and project folders are not imported today; a duplicate key and a move without `moved` in the HCL layout.
2. Confirm the cause of the slow plan (above): both we and a reviewer suspect one module instance per project. If today's layout gets as fast with `for_each` on resources, speed does not decide.
3. Give the owner the comparison in the chat: pros, cons, conditions for each, a recommendation. The best answer may take parts of both, such as `modules/team` and links by reference with today's
   checks. State plainly where the HCL layout is better than what we have.
4. Delete the scratch folders `verA`, `scaleA`, `scaleB`, `ev1`, `ev2`. Ask the owner before the worktree or its branch goes.
5. Close SQ-224 and delete this folder in the same commit.

## Traps

- Commands run through `mise exec -C <this repository>` load `.mise.local.toml` with the address and token of the testbed. For another instance call the pinned `tofu` binary and set
  `TF_VAR_sonar_host`.
- A missing variable makes `tofu plan` wait for input: set `TF_INPUT=0`.
- Two kinds of names exist on the testbed already, such as `payments:billing`: check before a script creates and deletes.

## Waiting for the owner

- SQ-221: refuse group names with fewer than 3 characters? Recommended: yes.
- Does the custom provider of the older code have the same resource types as this one, or its own? It decides between moving the state and starting with an empty one.
- OpenTofu 1.13.13 and provider 0.16.31: offered, not approved. SQ-98 (`main`) and SQ-126 (state encryption): deferred.
