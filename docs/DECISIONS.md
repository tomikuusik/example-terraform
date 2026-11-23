# Decisions

Decisions agents made without asking, newest first. Each names its item (`git log --grep SQ-n`).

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
