# A webhook or link that leaves the data is deleted. Access and the new code definition stay, like the gate: a deleted line
# must not lock a team out.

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
  for_each = var.permissions

  project_key = sonarqube_project.this.project
  group_name  = each.key
  permissions = each.value

  lifecycle {
    destroy = false
  }
}

resource "sonarqube_new_code_periods" "this" {
  count = var.new_code_days == null ? 0 : 1

  project = sonarqube_project.this.project
  type    = "NUMBER_OF_DAYS"
  value   = tostring(var.new_code_days)

  lifecycle {
    destroy = false
  }
}
