# Design

Why each part of this repository is built as it is, what was rejected, what it costs, and how to change the code. How to use it:
[README.md](README.md).

Who decided what, and what was tried: [docs/DECISIONS.md](docs/DECISIONS.md). The design of the bootstrap: [bootstrap/README.md](bootstrap/README.md#design). <!-- dev-only -->

| You want to | Read |
|---|---|
| Understand the whole in five minutes | [What shapes the design](#what-shapes-the-design), [From a file to SonarQube](#from-a-file-to-sonarqube) |
| Know why something is as it is | [Structure](#structure), [Checks](#checks), [Modules](#modules), [State](#state), [Scripts and CI](#scripts-and-ci) |
| Change the code | [Change the code](#change-the-code) |
| Update the provider | [Update a version](#update-a-version), [Provider behaviour](#provider-behaviour) |

## What shapes the design

| Fact | What follows from it |
|---|---|
| A deleted project loses its analysis history for good. | OpenTofu forgets a project that leaves the data, and never deletes it ([Forget, not delete](#forget-not-delete)). |
| Every environment loads the same data, and differs in a few values. | The data holds values only: an environment can filter and override a value, not a resource ([Data and modules are apart](#data-and-modules-are-apart)). |
| The provider replaces some objects on a small change, and does not read everything back. | Some values are set at creation only, and a `check` warns about the difference ([Set at creation only](#set-at-creation-only)). |
| SonarQube copies a rule change of a quality profile to every profile that inherits from it. | Rules are applied parent first ([Rules by inheritance depth](#rules-by-inheritance-depth)). |
| An OpenTofu type drops an attribute that it does not know, without a message. | The attributes are compared ([Unknown attributes](#unknown-attributes)). |
| OpenTofu runs with the token of an administrator. | A team owns JSON files, not code ([A project is a JSON file](#a-project-is-a-json-file)). |
| The state is kept in JFrog Artifactory. | `backend "remote"` ([Backend](#backend)). |

## From a file to SonarQube

```
platform/ ── names, exceptions ──► teams/ ◄── teams/<team>/data/*.json, custom.tf
    │                                │
    │ gates, profiles, templates     │ projects, applications, portfolios
    ▼                                ▼
environments/<env>: one root module, one state ◄── teams/<team>/<project>/ (code)
    │
    ├─► modules/platform, modules/quality_profiles
    ├─► modules/project           (after these two)
    ├─► modules/application       (after the projects)
    └─► modules/portfolio         (after projects and applications)
```

What happens to `teams/payments/data/generated/billing.json`:

1. `teams/payments/data/outputs.tf` reads every JSON file of the folder, and the entries of `custom.tf`. It has no logic of its own.
2. `teams/main.tf` puts the team defaults under each project and passes the result to `teams/_schema`, which gives each attribute its
   type and default value and validates it.
3. `teams/main.tf` adds the tag `team-payments`, puts a gate exception in place of the gate, and leaves out the teams that the environment does
   not manage (`managed`).
4. `teams/outputs.tf` refuses an unknown attribute, a key in two teams, and a gate or profile that `platform/` lacks. It looks at every team, so a
   mistake stops the plan of every environment.
5. `environments/<env>/main.tf` calls `modules/project` once per project, with one argument per attribute. `imports.tf` imports the project when the
   adopt file lists it.
6. `modules/project` holds the resources: the project, its associations, binding, webhooks, links, access and new code definition.

A resource address is a module call, a resource name and a key: `module.project["acme:billing"].sonarqube_project.this`.

## Structure

### Data and modules are apart

`platform/`, `teams/*.tf` and `teams/<team>/data/` have no resource; `modules/` has no value and reads no file. Only a root module names both.

- **Why:** every environment loads the same data and then filters it (`managed`) and overrides it (`locals.tf`). That works with
  values, not with resources. And a module that gets
  [everything passed in](https://opentofu.org/docs/language/modules/develop/composition/#dependency-inversion) can be used with other values, in a test
  or a project folder.
- **Exception:** a project folder holds resources and calls modules, so that all of a team is in one place. The line between values and code
  is at `data/`, not at `teams/`.
- **Exception:** what a tier of `access` may do is a table in `modules/project/access.tf`, so that the data and a project folder share it.

### One root module and one state per environment

- **Why:** one plan shows everything, and one apply puts a new gate in place before the project that uses it. Each environment has its own
  instance, token and state, so a mistake with one state does not reach another. HashiCorp's style guide recommends
  [a directory for each environment](https://developer.hashicorp.com/terraform/language/style#multiple-environments).
- **Not workspaces:** they share one backend and one configuration, and are
  [not a suitable isolation mechanism](https://opentofu.org/docs/cli/workspaces/#when-not-to-use-multiple-workspaces) for environments with their own
  credentials.
- **Not a state per kind,** platform and projects: that was built first. The order between a gate and its project was then the order in which
  people applied.
- **Not a state per team:** each needs a backend, a run in CI and an apply after the platform. It would keep a mistake inside one team, which
  counts once a team has a token of its own. Then its project folder can become a root module.
- **Price:** every plan reads every project ([Limits](README.md#limits), State size and plan time). [Splitting](#split-the-root-module) is possible later.

### The platform data is shared

- **Why:** with a copy per environment, test and prod drift apart, and the check of the shared team data would not know which copy to
  look in. What differs per environment is one entry in its `locals.tf`; `main.tf` is the same in every environment.
- **Price:** a mistake reaches every environment that applies it. Apply to test first ([Initialise prod](environments/README.md#initialise-prod), step 6).

### A project is a JSON file

| Way | For | Why it exists |
|---|---|---|
| `generated/<name>.json` | Nearly every project | A file is inert: a team can own it in `CODEOWNERS` without owning code. Adding or removing a project is adding or removing a file. |
| `custom.tf` | Entries from a loop or a computed value | JSON has no expressions. |
| Project folder | A gate, a permission template or a secret of its own | It is code, with every resource of the provider. |

- **The key is inside the file** and the file name is free: keys often hold `:`, which Windows does not allow in a file name.
- **Not a JSON Schema for the editor:** a third copy of the types, and one more tool in CI. `scripts/check teams` finds the same mistakes.

### A folder and a module per team

- **Why a registry (`teams/teams.tf`):** a module `source` must be known at `tofu init`
  ([module sources](https://opentofu.org/docs/language/modules/sources/)), so no loop can call a module per folder. A team folder that is not
  registered fails the plan.
- **Why a module at all:** `custom.tf` is HCL, and OpenTofu reads HCL only as part of a module. JSON files alone could be found with `fileset`, without a
  registry and a loader per team. That was tried, with the same result; every team keeps the way to HCL instead.
- **`unowned` and `cleanup` are ordinary team folders:** SonarQube lists their projects by tag and portfolio, without code of their own.

### The team is a tag, not part of the key

- **Why:** a key must not hold what changes. A project that moves to another team changes a tag; a changed key breaks every scanner configuration. Portfolios
  select [by tag](https://docs.sonarsource.com/sonarqube-server/project-administration/managing-portfolios#adding-a-project-to-a-portfolio).
- **Price:** two teams could claim one key, so `teams/` checks for it, and there is no permission template per team, because a template matches by key. `access` in the files of the team does that job.

### Access is in the project, not in a template

- **Why:** SonarQube copies a [permission template](https://docs.sonarsource.com/sonarqube-server/instance-administration/user-management/user-permissions#permission-templates) to a
  project once, when it is created. A later change reaches no project that exists, and the provider has no resource that applies a template again. A
  permission on the project follows every change, and the plan shows it.
- **Why tiers:** a team names groups, and the platform team says once what a developer or a CI account may do. `permissions` is for the exception.
- **Why no tier changes the project:** what somebody sets in the UI, the next apply undoes or no plan shows.
- **Why one template is left:** a new private project needs one that lets the user of OpenTofu in. Permissions on the project come too late: they need
  the project first.
- **Price:** one resource per group and project ([Limits](README.md#limits), State size and plan time).

### Values that a team shares or borrows

- **`like`:** a gate that follows another one instead of copying it. One level only: it is enough, and OpenTofu has no recursion to follow more. `null`
  leaves a condition out, because a merge can only add or replace.
- **Team defaults:** merged under each project in `teams/main.tf`, not in the team folders, so that no folder needs code for it. The merge is shallow:
  an attribute in the project file replaces the whole default.
- **Gate exceptions:** the file belongs to the platform team, so a team cannot give itself one. After its last day the exception names the
  gate of the project, or the default one: a gate that is only taken away would stay in SonarQube. The date comes from
  [`plantimestamp()`](https://opentofu.org/docs/language/functions/plantimestamp/), which is meant for conditions; here only its day counts, so two plans of one day agree.
- **Not a nightly apply** to end an exception: every apply also undoes what someone changed in the UI, and nobody would be there to look.

### Teams come to an environment one at a time

- **Why `managed` is one list:** a project has the same address in every environment, so taking a team over is an import and moves nothing.
- **Why the filter is in `teams/`:** an application or portfolio that lists a project of a team that is not managed yet has to wait too, and that needs all
  the data.

## Checks

### In one place

The checks across teams and against `platform/` are preconditions of the outputs of `teams/`. A
[variable validation](https://opentofu.org/docs/language/expressions/custom-conditions/#input-variable-validation) in `_schema` sees one team only.

- **Why not in the team folders:** each has a copy of the loader, and an old copy would skip a new check without a message.
- **Why `scripts/check teams` is a plan:** `tofu validate` does not evaluate preconditions of outputs. The plan needs no provider and no token,
  because `teams/` has no resource.
- **Not a data source** that looks up the gate: one more request per project and plan, and a typo would not be found offline.

### Unknown attributes

A type conversion [discards an attribute that the type lacks](https://opentofu.org/docs/language/expressions/type-constraints/#structural-types): `gaet` for `gate` would be a
project without a gate. So `teams/main.tf` compares what went into the schema with what came out.

- **For everything else a list of names** (`platform/attributes.tf`, `teams/main.tf`): the types are in `modules/`, which the data does not refer to.
- **Rejected:** a second variable of type `any`, which OpenTofu
  [advises against](https://opentofu.org/docs/language/expressions/type-constraints/); [symbol libraries](https://opentofu.org/docs/language/symbol-libraries/),
  shared types that are still experimental.

### What is not checked

A value that is possible but not meant, such as a coverage of `0.85`, passes: whoever reads the plan sees it. A file outside a team folder is not in the plan at all, and an
unknown `alm` fails in the apply. That is accepted: every check is code that somebody has to maintain.

## Modules

### Forget, not delete

A project, its associations, an application, a portfolio and a quality profile have
[`destroy = false`](https://opentofu.org/docs/language/resources/behavior/#lifecycle-customizations).

- **A project,** because its history cannot be built again. Removing one is a plan with `to forget` that somebody reviews.
- **What a project is given** (gate, profiles, binding, new code definition): an attribute that is absent is *not managed*, so taking it out changes
  nothing.
- **A quality profile,** because projects outside the data may use it, and SonarQube deletes the profiles that inherit from it too.
- **An application or portfolio,** because an environment holds it back while it lists a project of a team that is not managed: moving that project would
  otherwise delete it.
- **Deleted all the same:** gates, templates, settings and integrations, because the data can build them again; webhooks and links, because an old webhook must not
  go on sending; the access of a group, because nobody would see that a group that left still has it; profile rules, because a rule that leaves the data must be off.
- **Not `prevent_destroy`:** next to `destroy = false` it has no effect. Alone it is not enough: when a project folder is removed, its `prevent_destroy` goes too.
  Tried: the project was deleted.
- **A change of `destroy = false` counts from the next apply:** OpenTofu keeps it in the state. Whoever has applied a version in which permissions were
  forgotten applies once before a group is taken out, or the group keeps its access.
- **Price:** taking an attribute away does not undo it in SonarQube ([What leaving the data means](README.md#what-leaving-the-data-means)). And a replacement is not
  refused but becomes forget and create, which is why the next choice exists.

### Set at creation only

The name of a project, the visibility of a portfolio, and the name, parent and default flag of a profile are in
[`ignore_changes`](https://opentofu.org/docs/language/resources/behavior/#ignore_changes): for the provider, a change means a new object.

- **Why a [`check`](https://opentofu.org/docs/language/checks/) beside it:** it warns and does not stop. A scanner renames a project by itself, and that must not
  block the plan of all others.
- **No check for `parent`:** the provider does not read it, so OpenTofu cannot see a difference.

### Rules by inheritance depth

SonarQube reflects an activation or deactivation in a parent [in its children, whatever the status of the rule there](https://docs.sonarsource.com/sonarqube-server/quality-standards-administration/managing-quality-profiles/understanding-quality-profiles#quality-profile-inheritance),
and a changed severity or parameter where the child does not override it. Applied in any order, 2 rules of 66 profiles failed and 3 were lost in grandchildren, and the next plan showed `No changes`.

- **So** `modules/quality_profiles/rules.tf` gives every profile a depth and applies depth 0 first. Each profile also carries a hash of the rules of its ancestors. When
  it changes, [`replace_triggered_by`](https://opentofu.org/docs/language/resources/tf-data/#example-usage-data-for-replace_triggered_by) applies the rules of that profile again.
- **Why five blocks that look the same:** OpenTofu has no recursion, and `depends_on` takes no expression. A deeper chain fails the plan.
- **Why a nested module:** one instance per profile lets all its rules name the same `terraform_data`.
- **Not `reset`** for a rule written as `{}`: SonarQube ignores it for a rule that is off, so the rule stays off. **Not a `check`** that reads the active rules: no plan
  would be empty any more. Both were tried.
- **Price:** for a moment during such an apply, a rule of `activate` is off and one of `deactivate` is on. The profiles themselves are not ordered: a depth in their address would replace a profile that
  changes its parent ([Limits](README.md#limits), Quality profiles).

### Addresses

- **`for_each` with the key that SonarQube uses:** project key, gate name, `<language>/<profile>`. No team, folder or position is in it, so moving a file or
  adding one changes no other address. A profile rule is the exception: the depth of its profile is in the address, so a parent on another level destroys and creates its rules. The keys must be
  [known in the plan](https://opentofu.org/docs/language/meta-arguments/for_each/#limitations-on-values-used-in-for_each), which they are.
- **[`enabled`](https://opentofu.org/docs/language/meta-arguments/enabled/)** for the gate association, the binding and the new code definition of a project: there is one
  or none. It needs OpenTofu 1.11 and replaces `count = … ? 1 : 0`.
- **A changed key** is a [`moved` block](https://opentofu.org/docs/language/modules/develop/refactoring/#moved-block-syntax): the provider renames a project key and a gate in place.

### Variables

- **One per attribute** in `modules/project`, `application` and `portfolio`, so that a call in a project folder reads like a resource. The price is one more line per
  attribute in each root module.
- **A map** in `modules/platform` and `modules/quality_profiles`: "one default at most" and the depth of a profile need all entries at once.
- **Secrets apart from their keys:** a sensitive value [cannot be a `for_each` key](https://opentofu.org/docs/language/meta-arguments/for_each/#limitations-on-values-used-in-for_each).
  So the data lists the keys, a sensitive variable holds the values, and a precondition names a key without a value.

### Order between modules

A project names its gate, profiles and integration by name, so OpenTofu sees no dependency. `depends_on` between the modules gives the order. OpenTofu calls it
[a last resort](https://opentofu.org/docs/language/meta-arguments/depends_on/#processing-and-planning-consequences), because it can make values unknown in the plan; these modules read
no data source, so nothing is. A project folder refers to a gate of its own directly, and needs none for it.

## State

### Adopt files

`imports.tf` has one [`import` block with `for_each`](https://opentofu.org/docs/language/import/#importing-multiple-resources) per kind. What exists on an instance is a list in
`adopt.auto.tfvars.json`.

- **Why:** the list differs per instance, the blocks do not, and whoever writes the list needs no resource address. A block whose object is in the state
  [does nothing](https://opentofu.org/docs/language/import/#plan-and-apply-an-import), so it can stay.
- **Imported are only objects whose creation would fail or make a duplicate.** Not webhooks, links and GitHub integrations: delete those in SonarQube first
  ([Project file](README.md#project-file)). Everything else is applied again with the same value.
- **Not IDs from data sources:** that would also adopt what only has the same name.

### Backend

`backend "remote"`, one remote workspace per environment, named in full.

- **Why `remote`:** JFrog [documents it](https://docs.jfrog.com/artifactory/docs/terraform-opentofu-and-terraform-backend-repositories) for Artifactory, with locking and state history. OpenTofu itself
  [recommends `cloud`](https://opentofu.org/docs/language/settings/backends/remote/) instead; JFrog documents only `remote`.
- **Why the full name and no `prefix`:** with a prefix, somebody has to select a workspace, and a forgotten one is the state of another environment.
- **The state is not encrypted by OpenTofu.** It holds secrets in plain text ([Limits](README.md#limits)).
  [State encryption](https://opentofu.org/docs/language/state/encryption/) would hide them. It is not used so far: a lost key is a lost state, and nobody has tried it
  with Artifactory. Until then, the read access to the backend is what protects the secrets.

## Scripts and CI

### Two scripts with a saved plan between them

`scripts/apply` applies the file that `scripts/plan` wrote, and nothing else. By hand, that is the plan you read; in CI, the plan in the log is what was applied. An apply without
a saved plan would plan again. OpenTofu refuses a saved plan when the state has changed since. The price: the file holds secrets.

- **Bash, not a task runner:** the same script runs on a machine, in the image and in CI, and the image needs nothing more than `bash` for it.
- **`scripts/functions.sh` first:** strict mode, the repository root as working folder, and the refusal of a wrong `MISE_ENV` are written once.
- **`exec` at the end:** a cancelled run signals one process only
  ([SIGINT, after 7.5 s SIGTERM, after 2.5 s more the end](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-cancellation)). With `exec` that is `tofu`, which releases the lock when it finishes within these 10
  seconds. If not, the state stays locked ([CI](README.md#ci)).

### One image

- **Each tool is copied from its official image** onto Alpine: one line per tool, for every architecture, without a download script. It is
  [how OpenTofu asks to be installed](https://opentofu.org/docs/intro/install/docker/) in an image.
- **CI does not use mise,** so the versions are in `mise.toml` and in the `Dockerfile`. A test compares them. <!-- dev-only -->
- **Buildah builds, podman runs:** both are on GitHub's runners and need no daemon, and they share a store, which Docker does not see. On a machine,
  `scripts/docker-run` does the same with Docker. Both pass variables by name, so no value is on a command line.

### The steps of the workflow

| Step | Why there |
|---|---|
| Copy the checkout to the temporary folder | The saved plan holds secrets. GitHub empties that folder after the job; the checkout of a self-hosted runner stays. |
| Checks before *Read secrets* | A typo fails before a secret is on the runner. It is no protection from a hostile branch: the plan runs the code of the branch with the token. |
| Plan and apply in one job | The plan file is not passed on. The price: the plan that is applied is made after the merge, and can differ from the one in the pull request. |
| Apply on every push to `main` | The merge is the approval. So `main` needs protection ([CI](README.md#ci)). |
| Push the state that the apply could not save | The `remote` backend stays locked after a refused upload and OpenTofu writes `errored.tfstate`. Without this step it is gone with the job, and the next plan creates again what that apply had created. `-lock=false`, because the failed apply holds the lock. |

- **Options of a run by hand** go in as [`TF_CLI_ARGS_plan`](https://opentofu.org/docs/cli/config/environment-variables/), which OpenTofu reads itself: no shell parses them.
- **`-lockfile=readonly`:** without an entry in the lock file, `tofu init` trusts whatever the registry delivers and writes its checksum down. That checksum is the only check of the
  provider: its registry entry has no signing key.
- **The concurrency group** has the event and the environment in it: GitHub
  [cancels a waiting run](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency#using-concurrency-in-different-scenarios) of the same group, and a run by hand must not
  cancel a merge. The state itself is protected by its lock, which both scripts wait five minutes for.
- **One matrix for test and prod,** not two jobs in order: each has its own instance and state, and one failing does not stop the other. For test first, leave prod out of the matrix and
  start it by hand when test is right.

<!-- dev-only:start -->
### Tests and the clean copy

- **`tofu test`** checks what a module plans from given values, with a mock provider. **pytest** checks what it cannot see: `teams/` with other team folders, the scripts, files that must agree, the docs. Neither
  needs a SonarQube; whether an apply works is tried on the testbed.
- **CI runs four checks and no tests** (owner): the image has no development tools, and agents run all checks before a commit. `tofu test` would run in the image, but not with `-lockfile=readonly`: the
  modules have no lock file in git.
- **`./export`** makes the copy for outside readers from one source: `export-ignore` for whole files, a feature of `git archive`, and `dev-only` for lines, which git cannot do. `tests/test_export.py` keeps it right.

<!-- dev-only:end -->
## Change the code

After each change: `scripts/check`.
And `scripts/test`. <!-- dev-only -->

### Add an attribute to the project file

1. Look in the docs of the provider whether one of its resources takes the value. A project has no `description`, for example.
2. Add the type to `teams/_schema/variables.tf`, `optional(…)`, with a validation if a wrong value would only fail in the apply.
3. Add a variable of the same name to `modules/project/variables.tf`, in alphabetical order and with a default, because project folders call the module too. A new resource gets
   `destroy = false`, unless it must end with the data.
4. Pass it in the call of `module "project"` in `environments/<env>/main.tf` of every environment.
5. Add the row in [Project file](README.md#project-file), and say what happens when it leaves the data.

`tests/test_schema.py` fails when step 2, 3 or 4 is missing. Add the attribute to `teams/_schema/tests/schema.tftest.hcl`, <!-- dev-only -->
`environments/<env>/tests/test.tftest.hcl` and `tests/test_data.py`, and test the resource in `modules/project/tests`. <!-- dev-only -->
When the bootstrap does not read the attribute, add it to `BY_HAND` in `bootstrap/src/sonar_iac_bootstrap/projects.py`: else a new run drops it. <!-- dev-only -->

### Add an attribute to other data

| Data | Type | Name list |
|---|---|---|
| Gates, templates, settings | `modules/platform/variables.tf` | `platform/attributes.tf` |
| Quality profiles | `modules/quality_profiles/variables.tf` | `platform/attributes.tf` |
| Applications, portfolios | `modules/application` or `modules/portfolio`, and the call in `environments/<env>/main.tf` | `teams/main.tf` |

Use the variable in the resource of the module, and add the attribute to its table in the [README](README.md#platform-data-files). When the call in `main.tf` lacks it, the value of an application
or portfolio is dropped without a message: plan once and look for it.
A new run of the bootstrap writes these files without an attribute that it does not read. <!-- dev-only -->

### Update a version

**The provider:**

1. Read its release notes, and go through [Provider behaviour](#provider-behaviour) in the source of the new version. A row that changed means: change what rests on it.
2. Write the version in `environments/<env>/terraform.tf` and run `tofu -chdir=environments/<env> init -backend=false -upgrade`, for every environment. Commit `.terraform.lock.hcl` too. The modules ask
   for a [minimum](https://opentofu.org/docs/language/providers/requirements/) and stay as they are, unless they need something new.
3. Plan against test. It must show `No changes`. Until something is applied, the way back is the old version in both files.
4. Change the version in the links of `README.md` and `DESIGN.md`, and in the first line of [Provider behaviour](#provider-behaviour).

**A tool:** in `mise.toml` and in the `Dockerfile`.
Then run `mise install`, and commit `mise.lock`. <!-- dev-only -->

### Split the root module

For when one plan takes too long. The work is on the state: the modules are already apart, and an address does not change when the new root module uses the same module call.

Do steps 2 to 5 in one go, and let nobody apply meanwhile: switch the workflow off, or merge nothing. An apply between them destroys the webhooks, links and access of every project, or creates
everything a second time. With more than one environment, split all of them, and do steps 2 to 4 for each before the merge.

1. On a branch, create the new root module `environments/<name>` with a backend and a `.mise.<name>.local.toml` of its own, and move the module calls that it takes over, with their `import`
   blocks, into it. Both keep the calls that only read data, `platform_data` and `projects_data`. Delete from `depends_on` what is no longer in the same root module, and in both the locals
   and variables that nothing uses any more. Add the folder to the matrix of CI. `scripts/check` must pass before you go on: CI runs it before it applies.
2. Run `tofu init` in the new root module. Save the state of the old one, `tofu state pull > ~/before.tfstate`, and push the same file into the empty state of the new one,
   `tofu state push ~/before.tfstate`.
3. In each of the two, `tofu state rm` the modules that the other one has.
4. Plan both from the branch: `No changes`. Nothing is imported, so webhooks, links and GitHub integrations move too.
5. Merge, then delete `~/before.tfstate`: it holds secrets.

`tests/test_environments.py` and `tests/test_schema.py` compare the folders of `environments/`, and have to learn about the second one. <!-- dev-only -->
Tried with the provider and a stand-in for SonarQube, not with a real one or a remote backend. Afterwards the order between the two root modules is the order in which you apply them.

## Provider behaviour

What the code and the guides rely on in `jdamata/sonarqube` 0.16.30, read in its
[source](https://github.com/jdamata/terraform-provider-sonarqube/tree/v0.16.30/sonarqube). File names are without `resource_sonarqube_`. *New object* means that the provider replaces the object when the attribute changes (`ForceNew`).

| Resource | Behaviour | Where in the source | What rests on it |
|---|---|---|---|
| Project | `name`: new object | `project.go`, schema | `ignore_changes`, `check` |
| Project | The key is changed in place | `project.go`, `Update` | [Change the key](README.md#change-or-move-a-project) |
| Project | A deleted project leaves the state without an error; another read error after the create marks it as tainted | `project.go`, `Read`, `Create` | [Fix a plan that fails](README.md#fix-a-plan-that-fails), `tofu untaint` |
| Project | With one `setting` in the code, every other setting of the project is reset | `setting.go`, `synchronizeSettings` | Project settings are not offered |
| Project | The import ID takes `?retrieve_badge_token=false`; the default is `true` | `project.go`, `Import` | `imports.tf`; no badge token in the state |
| Project | `tags` is a list, compared by position, and read only when there is at least one | `project.go`, schema, `Read` | `sort(distinct(…))` in `teams/main.tf`. Known gap: when somebody removes all tags, no plan shows it |
| Gate association | ID `<gate>/<project>`, split on `/` | `qualitygate_project_association.go`, `Read` | A name with `/` is refused in a project |
| Gate association | A project that is gone is an error | same | [Fix a plan that fails](README.md#fix-a-plan-that-fails), `state rm` |
| Gate association | A project without a gate of its own reads as the default gate | same | Known gap: a removed association is not seen when the data names the default gate |
| Profile association | ID `<profile>/<project>/<language>`; a renamed profile leaves the state without an error; a project key of 100 characters at most | `qualityprofile_project_association.go`, `Read` | A name with `/` is refused; [Retire or rename a quality profile](README.md#retire-or-rename-a-quality-profile) |
| Associations, binding, link, webhook, permissions, new code | The project key: new object | their schemas | [Change the key](README.md#change-or-move-a-project): forgotten or deleted, and created again |
| Quality gate | Read by name; a missing one is an error; the import ID is the name | `qualitygate.go`, `readQualityGateFromApi` | [Fix a plan that fails](README.md#fix-a-plan-that-fails), `imports.tf` |
| Quality gate | `name` is changed in place | `qualitygate.go`, `Update` | [Rename a gate](README.md#change-the-platform-data) |
| Quality gate | At least one condition, checked in the apply | `qualitygate.go`, `Create` | [Platform data files](README.md#platform-data-files) |
| Quality gate | Without the default flag, the gate named `Sonar way` becomes the default | `qualitygate.go`, `setDefaultQualityGate` | [What leaving the data means](README.md#what-leaving-the-data-means) |
| Quality profile | `name`, `language`, `is_default`, `parent`: new object; `parent` is not read | `qualityprofile.go`, schema, `Read` | `ignore_changes`, two `check` blocks |
| Quality profile | The ID is stored after the parent is set | `qualityprofile.go`, `Create` | Limits: a half-made child |
| Profile editor | Read by the name of the profile; a missing grant is an error; the first 25 only; no import | `qualityprofile_usergroup_association.go`, `Read` | [Retire or rename a quality profile](README.md#retire-or-rename-a-quality-profile), step 4; [Fix a plan that fails](README.md#fix-a-plan-that-fails) |
| Rule, activated | The read only checks that the rule exists | `qualityprofile_activate_rule.go`, `Read` | The hash of the ancestors |
| Rule, activated | Destroy switches it off; no impacts, no priority; `params` is `name=value;name=value` | same, `Delete`, `Create` | [Change the rules](README.md#change-the-rules-of-a-quality-profile), Limits, a validation |
| Rule, deactivated | Destroy switches it on; the read sees when it is on again; a rule that SonarQube no longer has is an error | `qualityprofile_deactivate_rule.go`, `Delete`, `Read` | [Change the rules](README.md#change-the-rules-of-a-quality-profile) |
| GitHub integration | No import; every attribute but `webhook_secret`: new object | `alm_github.go`, schema | [Manage a GitHub integration](README.md#manage-a-github-integration) |
| GitHub integration | An update expects status 200, SonarQube answers 204 | `alm_github.go`, `Update` | same |
| GitHub integration | The secrets are not marked as sensitive | `alm_github.go`, schema | `sensitive = true` on the variables |
| GitHub binding | Both flags are strings; `summary_comment_enabled` is `true` by default | `github_binding.go`, schema | `modules/project/main.tf` |
| Permission template | `name`: new object, and the read searches by it; `default` is not read | `permissions_template.go` | `sonarqube_permission_template_default`; [Rename or remove the default permission template](README.md#change-the-platform-data) |
| Default template | Destroy makes `Default template` the default | `permission_template_default.go`, `Delete` | [What leaving the data means](README.md#what-leaving-the-data-means) |
| Permissions | The create adds only, the read returns all; the read searches with the name of the group, which needs 3 characters | `permissions.go`, `Create`, `Read` | `access` and `permissions` of the project file |
| Setting | One of `value`, `values`, `field_values`; API v1 | `setting.go`, schema | Validations in `modules/platform` |
| Secured setting | Never read back; a failed update is stored as done | `secured_setting.go`, `Read`, `Update` | Limits, A secret whose apply failed |
| Link | `name` and `url`: new object | `project_links.go`, schema | Limits, Links |
| Portfolio | `visibility`: new object; refused below Enterprise edition; a missing one is an error; `tags`, `regexp` and projects are read only when not empty | `portfolio.go`, schema, `checkPortfolioSupport`, `readPortfolioFromApi` | `ignore_changes`, `check`; `portfolios = {}` |
| Application | An update takes out every project that only the state has; a key that SonarQube no longer knows is an error | `application.go`, `Update` | [Change the key](README.md#change-or-move-a-project) |
| Every resource | The values are in the URL. The error after a broken connection, a 5xx or a 429 prints it, except `token`, `password` and `secret` | `httpHelpers.go`, `httpRequestHelper`, `sanitizeSensitiveURLs` | Limits, Secrets in logs |
| Provider | Reads `api/system/info` first | `provider.go`, `configureProvider` | The token needs *Administer System* |
