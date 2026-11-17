# THE "BEFORE" PICTURE for the migration demo - deliberately naive:
# everything hard-coded in one file, one flat for_each per resource type,
# permission sets copy-pasted, the template referenced by ID.
# Do not copy this style; see modules/ for the target layout.

locals {
  projects = {
    "PAY:checkout"  = { name = "Checkout Service", team_group = "ACME.Team Payments" }
    "SRCH:indexer"  = { name = "Search Indexer", team_group = "ACME.Team Search" }
    "OLD:reporting" = { name = "Reporting (legacy)", team_group = null }
  }
  groups = ["ACME.SonarQube Admin", "ACME.SonarQube Developer", "ACME.SonarQube Service", "ACME.Team Payments", "ACME.Team Search"]

  admin     = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
  developer = ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]

  template_grants = {
    "ACME.SonarQube Admin"     = local.admin
    "ACME.SonarQube Developer" = local.developer
    "ACME.SonarQube Service"   = local.admin
  }
  project_grants = merge([
    for key, p in local.projects : merge(
      { for g, perms in local.template_grants : "${key}/${g}" => { key = key, group = g, permissions = perms } },
      p.team_group == null ? {} : { "${key}/${p.team_group}" = { key = key, group = p.team_group, permissions = local.developer } },
    )
  ]...)
}

resource "sonarqube_group" "groups" {
  for_each = toset(local.groups)
  name     = each.key
}

resource "sonarqube_group_member" "service" {
  name       = sonarqube_group.groups["ACME.SonarQube Service"].name
  login_name = "admin"
}

resource "sonarqube_permission_template" "default" {
  name    = "ACME Default"
  default = true
}

resource "sonarqube_permissions" "template_grants" {
  for_each    = local.template_grants
  template_id = sonarqube_permission_template.default.id # the new code uses template_name
  group_name  = sonarqube_group.groups[each.key].name
  permissions = each.value
}

resource "sonarqube_qualitygate" "legacy_relaxed" {
  name = "Legacy Relaxed"
  condition {
    metric    = "new_violations"
    op        = "GT"
    threshold = "10"
  }
}

resource "sonarqube_project" "projects" {
  for_each             = local.projects
  project              = each.key
  name                 = each.value.name
  visibility           = "public"
  retrieve_badge_token = false

  depends_on = [sonarqube_group_member.service, sonarqube_permissions.template_grants]
}

resource "sonarqube_permissions" "project_groups" {
  for_each    = local.project_grants
  project_key = sonarqube_project.projects[each.value.key].project
  group_name  = sonarqube_group.groups[each.value.group].name
  permissions = each.value.permissions
}

resource "sonarqube_qualitygate_project_association" "reporting" {
  gatename   = sonarqube_qualitygate.legacy_relaxed.name
  projectkey = sonarqube_project.projects["OLD:reporting"].project
}
