# Limits

What the provider, the API or the tools cannot do, and the workaround.

- **DevOps platforms.** Only GitHub is supported. The provider can't import a GitHub integration, so the
  bootstrap's `manage_alm` defaults to `false`: the integration is written key-only (unmanaged) and its
  bindings are managed, until you
  [manage it](../maintainer-guide/bootstrap/github.md#manage-the-github-integration-and-bindings).
- **Permission templates.** Only the default project permission template is modelled. The bootstrap's
  `config.md` lists everything else that stays unmanaged.
- **Web API v2.** The provider uses the v1 Web API, so what only v2 can set can't be managed: the permission `architectureadmin`
  (listed, never granted) is left out of grants, and the setting `sonar.multi-quality-mode.enabled` (MQR
  mode) fails the plan.
- **Upper-case logins.** Project grants to logins with upper-case letters (`user_roles`) are refused.
  Provider 0.16.30 creates them but can't read them back, so every apply would fail. Grant through a group.
- **Built-in link types.** Project links named like a built-in type (`homepage`, `ci`, `issue`, `scm`,
  `scm_dev`, any case) are refused by the plan. SonarQube types a link by its lower-cased
  name and refuses to delete these types (`Provided link cannot be deleted`), so deleting the project or the
  link would fail the apply. The scanner sets them (`sonar.links.*`).
- **Project names.** A project's `name` is set at creation only. Provider 0.16.30 would replace the
  project, which `prevent_destroy` refuses, so later changes in its file are ignored; the plan warns while the
  file and SonarQube differ. Rename it in the UI.
- **Quality profiles.** A profile is never replaced. Provider 0.16.30 replaces on a `name`, `language` or
  `is_default` change, and a replace deletes its UI-tuned rules and every profile inheriting from it. The importer
  doesn't read `parent` back either. So `parent` and `is_default` are set at creation only (move the default in the UI; the plan warns while the file
  differs from SonarQube, or for `parent` from its value at creation), and a changed `name` stops
  the plan (rename in the UI first, then in its file). To stop managing a profile, delete its file with its
  `removed` block ([Tools reference](tools.md#approve-cleanup)); the file alone plans a destroy, which
  `bin/project-guard` refuses.
- **More than 10,000 projects.** `bin/sonar-usage` pages through `projects/search`, which stops at 10,000
  results, and asks `measures/search` for 100 keys at a time, its maximum. A larger instance needs the listing
  split by key prefix (`q=`).
- **An environment's own team folders.** The tools look for them only in `environments/<env>/projects/`.
  A root with a `teams.tf` calls them there (`folders`); one without (`example`) calls them in its `main.tf`, and
  the tools do not read where it points. Keep them in `projects/`, or teach `Repository.stores` to read the root's
  module sources.
