resource "sonarqube_project" "this" {
  project              = var.key
  name                 = var.name
  visibility           = var.visibility
  tags                 = var.tags
  retrieve_badge_token = false

  lifecycle {
    prevent_destroy = true
    ignore_changes  = [name]
  }
}

resource "sonarqube_qualitygate_project_association" "this" {
  count = var.gate == null ? 0 : 1

  gatename   = var.gate
  projectkey = sonarqube_project.this.project
}

resource "sonarqube_qualityprofile_project_association" "this" {
  for_each = var.profiles

  project         = sonarqube_project.this.project
  language        = each.key
  quality_profile = each.value
}

resource "sonarqube_github_binding" "this" {
  count = var.alm == null ? 0 : 1

  alm_setting = var.alm
  project     = sonarqube_project.this.project
  repository  = var.repo
  monorepo    = var.monorepo ? "true" : "false"

  summary_comment_enabled = var.summary_comment_enabled == null ? null : tostring(var.summary_comment_enabled)
}

check "name_is_set_at_creation" {
  assert {
    condition     = sonarqube_project.this.name == var.name
    error_message = "Project ${var.key}: name is \"${var.name}\" in the data but \"${sonarqube_project.this.name}\" in SonarQube, and the apply ignores a later change. Rename the project in SonarQube (Project Settings > Update Key/Name), or set the data back."
  }
}
