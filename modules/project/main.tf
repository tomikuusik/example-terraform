# Every resource here is forgotten, not destroyed, when it leaves the data (destroy = false):
# the project, its gate, its profiles and its binding stay in SonarQube as they are.

resource "sonarqube_project" "this" {
  project    = var.key
  name       = var.name
  visibility = var.visibility
  tags       = var.tags

  # The import ID in imports.tf of the root module carries the same flag.
  retrieve_badge_token = false

  lifecycle {
    destroy = false

    # The provider replaces a project when its name changes: OpenTofu would forget it, and fail to create it again.
    ignore_changes = [name]
  }
}

resource "sonarqube_qualitygate_project_association" "this" {
  gatename   = var.gate
  projectkey = sonarqube_project.this.project

  lifecycle {
    enabled = var.gate != null
    destroy = false
  }
}

resource "sonarqube_qualityprofile_project_association" "this" {
  for_each = var.profiles

  project         = sonarqube_project.this.project
  language        = each.key
  quality_profile = each.value

  lifecycle {
    destroy = false
  }
}

resource "sonarqube_github_binding" "this" {
  alm_setting = var.alm
  project     = sonarqube_project.this.project
  repository  = var.repo

  # The provider takes both flags as strings.
  monorepo                = var.monorepo ? "true" : "false"
  summary_comment_enabled = var.summary_comment_enabled == null ? null : tostring(var.summary_comment_enabled)

  lifecycle {
    enabled = var.alm != null
    destroy = false
  }
}

check "name_is_set_at_creation" {
  assert {
    condition     = sonarqube_project.this.name == var.name
    error_message = "Project ${var.key}: name is \"${var.name}\" in the data but \"${sonarqube_project.this.name}\" in SonarQube, and the apply ignores a later change. Set sonar.projectName in the scanner, so that the next analysis of the main branch renames the project, or set the data back."
  }
}
