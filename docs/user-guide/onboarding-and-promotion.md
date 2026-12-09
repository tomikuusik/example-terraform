# Onboarding and promotion

A project is *onboarded* when it has a data file. Until then, prod (`main`) holds it in a catch-all: it stays in
SonarQube, you keep editing it in the UI, and only three rules are enforced. Onboarding happens on `test` first;
*promotion* then makes the same files manage prod.

## Is my project onboarded?

| You see | It means |
|---|---|
| `data/projects/<team>/<KEY>.tf` | Onboarded on every environment. Change it with a pull request ([Change a project](change-a-project.md)). |
| `environments/test/projects/<team>/<KEY>.tf` | Onboarded on `test` only, waiting for promotion. Prod still holds it in the catch-all. |
| The key in `environments/main/unmanaged.auto.tfvars.json`, and an onboarding link on the project in SonarQube | Not onboarded on prod: in the catch-all. |

## What the catch-all does to your project

- OpenTofu knows the project and never deletes it. A project deleted in the UI is not created again.
- You keep changing everything else in the UI: name, tags, settings, other permissions, links, profiles.
- Three things are enforced on every catch-all project, set by the maintainers in `unmanaged_rules`:
  - the onboarding link (it points to this page or the team's guide);
  - the group permissions listed there;
  - the quality gate.

## How a team is onboarded

1. A maintainer generates your team folder on `test` from the test instance
   (`INTO=test mise run bootstrap -- all`), which writes `environments/test/projects/<team>/`.
2. Review the generated files with the maintainers and bring them up to the standard (tags, permissions, gate,
   profiles). Each change is a pull request planned and applied on `test`.
3. When `test` is right, the maintainers run `mise run project:promote -- test <team>`. It moves the folder to
   `data/projects/<team>` and takes your projects out of prod's catch-all with `moved` blocks.
4. The pull request plans no change on `test`, and on prod only moves and updates: 0 to destroy.

After the apply, prod is managed by the files: **whatever the files do not set goes back to SonarQube's default**,
including changes made in the UI while the project was in the catch-all. Put what you want to keep into the files
on `test` before promotion.

The maintainer steps, in full: [Onboard through test, then prod](../maintainer-guide/bootstrap/onboarding.md#onboard-through-test-then-prod).
