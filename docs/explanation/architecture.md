# How it works

How the data files, modules and environments fit, which value wins, and what is deliberately not managed.

## How the pieces fit

The data files describe what should exist. `environments/<env>` is the root module OpenTofu runs. Its
variables are the platform data: `environments/base.tfvars.json`, with its `terraform.auto.tfvars.json` over it,
merged in `base.tf`; environment resources that need it use `local.*`. It calls three modules, top to bottom:

1. `modules/platform` takes each platform value as its own input, checks it and creates the instance-wide
   resources (`main.tf`). Groups the template grants must wait for go in its `after` input. It outputs
   `conventions`: what every project follows.
2. Each data folder is a module: `data/quality_gates` (`module.gates`) and `data/quality_profiles`
   (`module.profiles`) output `all`, module name to object.
3. Each team folder (`module.team_<folder>`, in `teams.tf`) gets `module.gates.all`, `module.profiles.all` and
   the conventions, and calls `modules/project` once per file, which applies and checks the conventions:
   standard groups and tags, permission sets into permissions. It waits for `module.platform`
   (`depends_on`), so new projects get the template's grants and bindings find their integration. The teams'
   `projects` outputs merge into `local.projects`.
4. `data/applications` and `data/portfolios` take `local.projects` (and the applications), so a view
   refers to each project as `var.projects["KEY"]`.

`tofu validate` checks every reference: a gate, profile, project or parent that doesn't exist fails it.

Nothing checks the SonarQube edition: what the data files contain is applied. Applications and bindings
need Developer edition or higher, portfolios Enterprise or higher; on a lower edition, their apply fails.

Resources only one environment has go in plain `.tf` files in `environments/<env>/`, next to `main.tf`.
The outputs of the folder modules (`module.team_<folder>.projects`, `module.gates.all`, `module.profiles.all`),
`module "platform"` (`alm_keys`), `local.projects` and the root variables give them the keys and names to
refer to.

Groups and users are never created. They exist in SonarQube (local, AD or SCIM), and the data refers to them
by name.

## Precedence

A project's configuration is what its file says; the team's values count only where the file names them
(`local.team.<field>`). Then `modules/project` adds the conventions:

- **Maps** written `merge(local.team.<field>, { … })` take the team's entries, the project's winning.
- **Lists** written `concat(local.team.<field>, [ … ])` take both.
- **Tags** are the union of `standard_tags` and the project's (with the team's, if it names them), lower-cased;
  characters SonarQube rejects become `-`. The `sof-…` and `service-…` tags are ordinary tags.
- **Standard groups** from `standard_groups` (platform data) are on every project, unless the project lists them in
  `exclude_standard_groups`.
- **Permissions SonarQube never lists on a project** are left out of its grants: `architectureadmin`, and on a
  public project `codeviewer` and `user`. Granting them would show as a change in every plan. A grant left empty
  is not managed.
- **A `null`** for a module input means its default (`nullable = false`), as an `optional()` attribute did.

`environments/main` outputs `projects_resolved` (`local.resolved`, from the team modules): what the conventions
made of each project.

## GitHub integration and bindings

SonarQube calls the link to GitHub, GitLab, Azure DevOps or Bitbucket a *DevOps Platform integration*. Its
API and the provider use the older name ALM (Application Lifecycle Management), as in `sonarqube_alm_github`
and the `alm` variable. The integration enables pull request decoration, importing repositories as projects,
and GitHub login.

It has two parts:

- **The integration**, in `alm` in the environment's `terraform.auto.tfvars.json`: one GitHub App registration, with secrets from
  `TF_VAR_alm_secrets`, or a key-only entry for one OpenTofu leaves alone. Its key is the name bindings
  refer to.
- **Bindings**, in project files: each links one project to one repository through that key.

The provider can't import an integration, and the API never returns its secrets. So OpenTofu can only
create an integration, and every create or update writes the secrets you give it.

## What is not managed, and why

- **Custom rules** (instances of template rules). Create them in the UI; a profile activates one by its key.
  Profile rules are managed (SQ-68): a SonarQube upgrade that removes or re-keys a rule fails the apply until
  the profile files follow, and the apply reverts a rule an editor changes in the UI. A rule activated only
  in the UI is not seen.
- **Gate editors.** Gates are code, so the next apply would revert a UI edit by an editor.
- **Plugins.** They are part of the server deployment (image, Helm chart), and installing one needs a
  restart.
