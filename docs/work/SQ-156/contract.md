# SQ-156 interfaces

The shared contract of SQ-157 to SQ-161. Deleted when SQ-156 closes.

## Files

| Path | Written by | Holds |
|---|---|---|
| `modules/unmanaged/` | hand (SQ-157) | The catch-all module. |
| `environments/<env>/unmanaged.tf` | hand, the same in every root with a `teams.tf` (SQ-157) | `module "unmanaged"` and the `import` block. |
| `environments/<env>/variables.tf` | hand, the same in every root | Adds `unmanaged` and `unmanaged_rules`. |
| `environments/<env>/unmanaged.auto.tfvars.json` | the bootstrap's `generate` (SQ-159), `sonar-iac promote` (SQ-158) | `{"unmanaged": {"<key>": {"name": "…", "visibility": "private"}}}`, keys sorted. |
| `environments/<env>/terraform.auto.tfvars.json` | hand | `unmanaged_rules`, per environment. |
| `environments/<env>/projects/<team>/` | `generate --into <env>` (SQ-159), the day-to-day tools | The environment's own team folders. |
| `environments/<env>/teams.tf` | `sonar-iac folders` (SQ-158) | `module "team_<ident(team)>"` per `data/projects/<team>` (source `../../data/projects/<team>`) and per own folder (source `./projects/<team>`); a team in both fails. |

## Variables (every root)

```hcl
variable "unmanaged" {
  type     = map(object({ name = string, visibility = string }))
  default  = {}
  nullable = false
}

variable "unmanaged_rules" {
  type = object({
    link              = optional(object({ name = string, url = string }))
    group_permissions = optional(map(set(string)), {})
    quality_gate      = optional(string)
  })
  default  = {}
  nullable = false
}
```

## Addresses

| Object | Catch-all address | After promotion |
|---|---|---|
| Project | `module.unmanaged.sonarqube_project.this["<key>"]` | `module.team_<t>.module.<m>.sonarqube_project.this` |
| Guide link | `module.unmanaged.sonarqube_project_links.guide["<key>"]` | none: destroyed |
| Group grant | `module.unmanaged.sonarqube_permissions.groups["<key>/<group>"]` | `module.team_<t>.module.<m>.sonarqube_permissions.groups["<group>"]` when the definition grants that group, else destroyed |
| Gate | `module.unmanaged.sonarqube_qualitygate_project_association.this["<key>"]` | `module.team_<t>.module.<m>.sonarqube_qualitygate_project_association.this[0]` when the resolved definition has a gate, else destroyed |

The root imports only the project: `import { for_each = var.unmanaged, to = module.unmanaged.sonarqube_project.this[each.key], id = "${each.key}?retrieve_badge_token=false" }`.
The project keeps `ignore_changes = all` and `prevent_destroy = var.prevent_destroy` (default `true`).

## Promotion

`sonar-iac promote <env> <team>` moves `environments/<env>/projects/<team>` to `data/projects/<team>`, removes the
team's keys from every `unmanaged.auto.tfvars.json`, and writes the `moved` blocks of the table above into
`moved_projects.tf` of each root whose map held a key. What the definition does not set is destroyed: SonarQube
resets it (owner, 2026-12-09).
