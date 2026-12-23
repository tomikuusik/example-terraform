# Review from a team's point of view (agent, 2026-12-23)

Member of `payments`, eight tasks and a dozen mistakes on both layouts, offline: mock plans, and plans of the real provider against a made-up state. Nothing was applied. Names here: **HCL** (it knew it as P)
and **today** (Q). It says itself that it was not fully blind: the project instructions in its context describe a repository like today's. Its claims are not checked by us yet.

**Verdict:** would rather work in the HCL layout. Seven of eight tasks stayed in one file of its own there; five in its own folder today. Today's layout catches more mistakes and suits teams that only fill in values.

| Mistake | HCL | Today |
|---|---|---|
| Misspelled attribute | **Not caught**: access removed, or the gate falls to that of the team | Plan error with project and attribute |
| Misspelled gate | Plan error with line | Plan error with project |
| Key of another team | **Not caught** by the plan | Plan error with both teams |
| Extra group on one project | Added to the team's | **No message**: replaces the team's access |
| `admin` as a tier | Error | Error |
| `admin` as a resource in the team's folder | **Not caught** | **Not caught**, also in `data/` once its `terraform.tf` names the provider |
| Same key twice in a team | **Silent** | Two files: error. File and `custom.tf`: **silent** |
| Folder that no environment calls | Missing argument is an error; new team folder: **silent** | Project folder: **silent**; new team folder: error |

**HCL, strengths:** a team's own gate, profile, webhook and links need nobody else; links are real references; about 10 files to learn against 20; faster (its own run: unchanged plan 44 s against 103 s).
**HCL, problems:** typos vanish; `imports.tf` names resources of a team, so a team that removes one breaks the plan of everybody; a project that moves to another team needs `moved`, because its address holds the team.
**Today, strengths:** the best checks; stable addresses, so a project moves between teams in place; one small file per project, few merge conflicts.
**Today, problems:** a webhook with a secret means rebuilding the project as a folder with `moved`; own gates and profiles are in `platform/`; an `access` in a project replaces that of the team; `mobile:app` in the adopt
file is ignored without a word, because it is a project folder; links and webhooks are not imported; the address of the instance is a variable, so a stray `TF_VAR_sonar_host` redirects a plan.

**What it would take across**
- Into HCL: a check for unknown attributes, for duplicate keys, for folders that nobody calls; addresses without the team.
- Into today's: access that adds to the team's, gates and profiles as objects in the team's folder, a fixed address, imports for links and webhooks, an error for a folder that nobody calls.
- Into both: a check of the plan's JSON in CI that refuses `admin` outside the template, and provisioners from team folders.
