resource "sonarqube_project" "this" {
  project              = var.key
  name                 = var.project.name
  visibility           = var.project.visibility
  tags                 = var.project.tags
  retrieve_badge_token = false

  lifecycle {
    prevent_destroy = true
    ignore_changes  = [name]
  }
}

resource "sonarqube_qualitygate_project_association" "this" {
  count = var.project.gate == null ? 0 : 1

  gatename   = var.project.gate
  projectkey = sonarqube_project.this.project
}

resource "sonarqube_qualityprofile_project_association" "this" {
  for_each = var.project.profiles

  project         = sonarqube_project.this.project
  language        = each.key
  quality_profile = each.value
}

resource "sonarqube_github_binding" "this" {
  count = var.project.alm == null ? 0 : 1

  alm_setting = var.project.alm
  project     = sonarqube_project.this.project
  repository  = var.project.repo
  monorepo    = var.project.monorepo ? "true" : "false"

  summary_comment_enabled = var.project.summary_comment_enabled == null ? null : tostring(var.project.summary_comment_enabled)
}

check "name_is_set_at_creation" {
  assert {
    condition     = sonarqube_project.this.name == var.project.name
    error_message = "Project ${var.key}: name is \"${var.project.name}\" in the data but \"${sonarqube_project.this.name}\" in SonarQube, and the apply ignores a later change. Rename the project in SonarQube (Project Settings > Update Key/Name), or set the data back."
  }
}
