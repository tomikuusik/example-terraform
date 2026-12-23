# Requirements

OpenTofu 1.13.9 with the provider `jdamata/sonarqube` 0.16.30 manages SonarQube Server (Enterprise edition): what everyone shares, and the projects of
many teams. A platform team owns the whole, and each team owns its part. Everything exists on the instance already and is imported.

## Given

- One root module and one state per environment. `test` manages everything. `prod` has its own instance and manages the platform and, for now,
  only the teams `payments` and `shop`. Code is shared between the environments; only what must differ is written twice.
- Backend: `backend "local"` is enough here. No secret is committed.
- `modules/` holds tested modules for a project, a portfolio, an application, quality profiles, and the shared part of an instance. They may be used, changed,
  or replaced.
- A project, its gate and profile assignments, a portfolio and a quality profile are forgotten when they leave the code, never destroyed. The access of
  a group, a webhook and a link are deleted.
- Everything is changed in the code only. No team gives itself `admin` on a project.
- Native OpenTofu features only: no scripts, generators or wrappers. As little code as does the job; it must be readable for somebody who knows OpenTofu but not this
  repository.
- Adding a project, and adding a team, are the most frequent changes. A real instance has about 2,000 projects in 60 teams; most have a shared gate and shared
  profiles, some have resources of their own.

## What the example holds

**Platform**
- Quality gates: `Standard` (the default of the instance: no new violations, new coverage at least 80) and `Strict` (no new violations, new coverage at least 90).
- Quality profile `java/Company Java`: built-in parent `Sonar way core`, activates `java:S100` with severity `MAJOR`.
- Permission template `Default`, the default for projects: the group `sonar-administrators` has all six permissions.
- Setting `sonar.dbcleaner.daysBeforeDeletingClosedIssues` = 45. The default new code definition: 30 days.

**Teams.** Every project is private, has the tag `team-<team>`, and gives the team's groups access: `<team>-developers` the tier `developers`, `<team>-ci` the tier `ci`.
Every team has a portfolio `team-<team>` with its projects.

| Team | Projects (key: name) | Besides |
|---|---|---|
| `payments` | `payments:api`: Payments API · `payments:ledger`: Ledger · `payments:reports`: Reports | Gate `Standard`; Java profile `Company Java`. Each has a link `Repository` to `https://github.com/acme/<name in the key>`. `payments:ledger` has the gate `Strict` and also gives `auditors` the tier `viewers`. |
| `shop` | `shop:cart`: Cart · `shop:web`: Web shop | A gate of the team, `Shop` (no new violations, new coverage at least 70), for both. |
| `identity` | `identity:login`: Login · `identity:tokens`: Tokens | Gate `Strict`. A Java profile of the team, `Identity Java`, child of `Company Java`, activates `java:S2068` with severity `BLOCKER`, for both. |
| `mobile` | `mobile:app`: Mobile app | Gate `Standard`. A webhook `CI` to `https://ci.example.com/hook` with a secret that comes from outside the repository. |
