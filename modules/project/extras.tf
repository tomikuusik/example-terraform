# A webhook, a link or the access of a group ends when it leaves the data. The new code definition stays, like the gate.

resource "sonarqube_webhook" "this" {
  for_each = var.webhooks

  project = sonarqube_project.this.project
  name    = each.key
  url     = each.value
}

resource "sonarqube_project_links" "this" {
  for_each = var.links

  project_key = sonarqube_project.this.project
  name        = each.key
  url         = each.value
}

resource "sonarqube_permissions" "this" {
  for_each = local.permissions

  project_key = sonarqube_project.this.project
  group_name  = each.key
  permissions = each.value

  lifecycle {
    # SonarQube refuses to take user or codeviewer away on a public project, and gives both to every group when it becomes private.
    replace_triggered_by = [sonarqube_project.this.visibility]
  }
}

resource "sonarqube_new_code_periods" "this" {
  project = sonarqube_project.this.project
  type    = "NUMBER_OF_DAYS"
  value   = tostring(var.new_code_days)

  lifecycle {
    enabled = var.new_code_days != null
    destroy = false
  }
}
