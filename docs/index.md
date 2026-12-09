# SonarQube configuration as code

This repository manages a SonarQube instance with OpenTofu. Every project, quality gate, quality profile,
application and portfolio is a small data file. A pull request plans the change on the `test` instance and then on
prod (`main`); merging it applies the reviewed plan.

## Who are you?

| You are | You want to | Start here |
|---|---|---|
| A team | Change your project, ask for a new one, move, rename or delete one | [Quick start: teams](getting-started/teams.md) |
| A team | Know why your project carries an onboarding link, and how it becomes code | [Onboarding and promotion](user-guide/onboarding-and-promotion.md) |
| A maintainer | Run a plan against an instance | [Quick start: maintainers](getting-started/maintainers.md) |
| A maintainer | Fill the repository from an existing instance | [Bootstrap](maintainer-guide/bootstrap/index.md) |
| Anyone | Look up a file, field, command or limit | [Reference](reference/layout.md) |
| Anyone | Understand how the pieces fit | [How it works](explanation/architecture.md) |

## In one minute

- **The data files are the source of truth.** `data/projects/<team>/<KEY>.tf` is one project; `data/quality_gates/`,
  `data/quality_profiles/`, `data/applications/` and `data/portfolios/` hold the shared objects;
  `environments/base.tfvars.json` holds the instance-wide settings.
- **Changes go through pull requests.** The GitHub issue form writes the pull request for you; you can also edit
  the files yourself. CI plans every environment, `test` first; a reviewer approves the apply.
- **Nothing is deleted by accident.** Moving, renaming and deleting a project write a `moved` or `removed` block,
  and every plan that would destroy a project, profile, application, portfolio or the permission template is refused.
- **Projects not onboarded yet** are still in SonarQube and still editable in the UI. Prod keeps them in a
  catch-all that enforces only an onboarding link, group permissions and a quality gate, until their team is
  promoted to code ([Onboarding and promotion](user-guide/onboarding-and-promotion.md)).

## How these docs are organized

| Section | For | Holds |
|---|---|---|
| Getting started | Everyone | The shortest path to a first result |
| User guide | Teams | Tasks on your own projects |
| Maintainer guide | Maintainers | Bootstrap, environments, CI, secrets, cleanup, troubleshooting |
| Reference | Look-ups | Every file, field, command, variable and limit |
| Explanation | Background | Why it works the way it does |
| Project records | Maintainers | Open work, decisions and audits |
