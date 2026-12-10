# Diagrams

How the setup works, as pictures. Each diagram links to the section that holds the text; this page adds no rule
of its own.

| Diagram | Shows |
|---|---|
| [The whole flow](#the-whole-flow) | Who changes the data, what OpenTofu runs, which instance it reaches |
| [Inside an environment](#inside-an-environment) | How `environments/<env>` wires the platform data, the modules and the data folders |
| [A project's way to code](#a-projects-way-to-code) | From the UI, through the catch-all and `test`, to `data/projects` |
| [The bootstrap](#the-bootstrap) | The three steps, and the files each one reads and writes |
| [CI](#ci) | What a pull request and a push to `main` run, in which order |
| [From an issue to a pull request](#from-an-issue-to-a-pull-request) | The issue form's way into the data files |
| [Who may touch what](#who-may-touch-what) | Which part runs OpenTofu, talks to SonarQube or to GitHub |

## The whole flow

The data files are the source of truth. Every environment runs the same `data/` against its own instance
([README](../README.md#sonarqube-configuration-as-code), [Work with the environments](../README.md#work-with-the-environments)).

```mermaid
flowchart LR
  subgraph writers["Who changes the data"]
    hand["Pull request, by hand"]
    form["GitHub issue form"]
    boot["bootstrap/ (once, GET only)"]
  end
  subgraph repo["This repository"]
    data["data/: gates, profiles, team folders, views"]
    base["environments/base.tfvars.json: platform data"]
    mods["modules/"]
    etest["environments/test"]
    eprod["environments/prod"]
  end
  hand --> data
  form -->|"issue-to-pr.yml"| data
  boot --> data
  boot --> base
  data --> etest
  data --> eprod
  base --> etest
  base --> eprod
  mods --> etest
  mods --> eprod
  etest -->|"tofu plan, apply"| stest[("SonarQube test")]
  eprod -->|"tofu plan, apply"| sprod[("SonarQube prod")]
  stest -.->|"read by"| boot
```

## Inside an environment

One root module per instance. It merges the platform data, then calls the modules top to bottom
([How the pieces fit](../README.md#how-the-pieces-fit), [Precedence](../README.md#precedence)).

```mermaid
flowchart TD
  basefile["environments/base.tfvars.json"] --> merge
  own["terraform.auto.tfvars.json (what differs here)"] --> merge
  merge["base.tf: merge, the environment wins"] --> platform
  secrets["secrets.enc.json or TF_VAR_*"] --> platform
  platform["module.platform: settings, permission template, integration"]
  platform -->|"conventions"| teams
  gates["module.gates: data/quality_gates"] -->|"all"| teams
  profiles["module.profiles: data/quality_profiles"] -->|"all"| teams
  teams["module.team_FOLDER (teams.tf): one modules/project per file"]
  teams -->|"projects"| projects["local.projects"]
  catchall["unmanaged.auto.tfvars.json + unmanaged_rules.tf"] --> unmanaged["module.unmanaged: the catch-all"]
  gates --> unmanaged
  platform --> unmanaged
  projects --> view["local.view_projects"]
  unmanaged -->|"keys"| view
  view --> apps["module.applications: data/applications"]
  view --> ports["module.portfolios: data/portfolios"]
  apps -->|"all"| ports
```

## A project's way to code

A project is onboarded when it has a data file. Until then the catch-all holds it: OpenTofu knows it, never
deletes it, and enforces only a link, group permissions and a quality gate
([Onboarding and promotion](../README.md#onboarding-and-promotion)).

```mermaid
stateDiagram-v2
  ui: In SonarQube only
  catchall: In the catch-all
  testfolder: Code on test only
  shared: Code on every environment
  [*] --> ui
  ui --> catchall: bootstrap with ONBOARD=none
  catchall --> testfolder: bootstrap generate with ONBOARD or INTO=test
  testfolder --> testfolder: pull requests, applied on test
  testfolder --> shared: project promote, with moved blocks
  shared --> shared: pull request or issue form
  shared --> [*]: delete, with a removed block
  note right of catchall
    unmanaged.auto.tfvars.json
    the rest stays editable in the UI
  end note
  note right of testfolder
    environments/test/projects/TEAM
    prod still holds it in its catch-all
  end note
  note right of shared
    data/projects/TEAM
    what the files do not set goes back to the default
  end note
```

## The bootstrap

Run once per environment, read-only. Each step reads only files, so any step can be run again on its own
([Steps and scripts](../bootstrap/README.md#steps-and-scripts), [Rerun a step](../bootstrap/README.md#rerun-a-step)).

```mermaid
flowchart LR
  sonar[("SonarQube")] -->|"GET"| fetch
  github[("GitHub")] -->|"GET"| fetch
  settings["bootstrap/bootstrap.yaml"] --> fetch
  settings --> transform
  settings --> generate
  fetch["fetch"] --> raw[".bootstrap/ENV/raw/"]
  raw --> transform["transform"]
  transform --> derived[".bootstrap/ENV/derived/ and reports/match.md"]
  raw --> generate["generate"]
  derived --> generate
  generate --> data["data/ and environments/base.tfvars.json (the source only)"]
  generate --> imports["environments/ENV/imports.tf"]
  generate --> unmanaged["environments/ENV/unmanaged.auto.tfvars.json"]
  generate --> report[".bootstrap/ENV/reports/config.md"]
  data --> plan["tofu plan: imports only, 0 to destroy"]
  imports --> plan
  unmanaged --> plan
  plan --> apply["tofu apply"]
  apply --> cleanup["delete imports.tf, commit"]
```

## CI

`test` goes first; a failed `test` stops `prod`, and nothing applies before the checks pass
([Run OpenTofu in CI](../README.md#run-opentofu-in-ci)).

```mermaid
flowchart TD
  pr(["Pull request"]) --> checks
  push(["Push to main"]) --> checks
  checks["checks.yml: bin/check, bin/test"] --> plantest
  subgraph envtest["environment.yml for test"]
    plantest["plan: bin/tofu-check, bin/tofu-plan"] -->|"push to main: sealed plan"| applytest["apply: bin/tofu-apply"]
  end
  applytest --> planprod
  plantest -->|"pull request: plan only"| planprod
  subgraph envprod["environment.yml for prod"]
    planprod["plan: bin/tofu-check, bin/tofu-plan"] -->|"push to main: sealed plan"| applyprod["apply: bin/tofu-apply"]
  end
  plantest -.->|"refused"| guard["bin/project-guard: a plan that deletes or replaces a guarded object"]
  planprod -.->|"refused"| guard
```

## From an issue to a pull request

A team asks for a project without touching HCL ([Quick start for teams](../README.md#quick-start-for-teams),
[`issue`](TOOLS.md#issue)).

```mermaid
sequenceDiagram
  actor Team
  actor Maintainer
  participant Issue as GitHub issue
  participant Flow as issue-to-pr.yml
  participant PR as Pull request
  participant CI as ci.yml
  Team->>Issue: fill in the issue form
  Maintainer->>Issue: add the label approved-request
  Issue->>Flow: starts the workflow
  Flow->>Flow: tools/bin/issue-request writes the data file
  Flow->>Flow: bin/check
  Flow->>PR: tools/bin/gh-pull-request opens it
  PR->>CI: plan for test and prod
  Maintainer->>PR: review the plan, merge
  PR->>CI: push to main
  CI->>CI: apply test, then prod
```

## Who may touch what

The boundaries are properties of the code, and checks enforce them ([Scripts](../README.md#scripts),
[Read-only by design](../bootstrap/README.md#read-only-by-design)).

```mermaid
flowchart LR
  subgraph local["Local files only"]
    tools["tools/src/sonar_iac: sonar-iac"]
    bootstrap["bootstrap/: sonar-iac-bootstrap"]
  end
  tofu["bin/tofu-*"]
  gh["tools/bin/gh-*"]
  tools -->|"reads and writes"| files["data/ and environments/"]
  bootstrap -->|"writes"| files
  bootstrap -->|"GET only"| sonar[("SonarQube")]
  bootstrap -->|"GET only"| github[("GitHub")]
  tofu -->|"the only place that runs OpenTofu"| files
  tofu -->|"plan, apply"| sonar
  gh -->|"writes to GitHub: pull requests, issues"| github
  tools -.->|"never imports"| bootstrap
```
