locals {
  # No tier may change the project itself: that is done in the code only.
  tiers = {
    ci         = ["scan"]
    developers = ["codeviewer", "issueadmin", "user"]
    security   = ["codeviewer", "securityhotspotadmin", "user"]
    viewers    = ["user"]
  }

  profiles = merge([
    for key, project in var.projects : {
      for language, name in merge(
        { for profile in var.profiles : profile.language => profile.name },
        { for profile in project.profiles : profile.language => profile.name },
      ) : "${key}/${language}" => { project = key, language = language, name = name }
    }
  ]...)

  # The groups of the team come last, so that no project can weaken them.
  access = merge([
    for key, project in var.projects : {
      for group, tier in merge(
        project.access,
        { "${var.name}-ci" = "ci", "${var.name}-developers" = "developers" },
      ) : "${key}/${group}" => { project = key, group = group, tier = tier }
    }
  ]...)
}

resource "sonarqube_project" "this" {
  for_each = var.projects

  project    = each.key
  name       = each.value.name
  visibility = "private"
  tags       = ["team-${var.name}"]

  # The import ID in environments/<env>/imports.tf carries the same flag.
  retrieve_badge_token = false

  lifecycle {
    destroy = false

    # The provider replaces a project when its name changes: OpenTofu would forget it, and fail to create it again.
    ignore_changes = [name]
  }
}

resource "sonarqube_qualitygate_project_association" "this" {
  for_each = var.projects

  projectkey = sonarqube_project.this[each.key].project
  gatename   = coalesce(each.value.gate, var.gate).name

  lifecycle {
    destroy = false
  }
}

resource "sonarqube_qualityprofile_project_association" "this" {
  for_each = local.profiles

  project         = sonarqube_project.this[each.value.project].project
  language        = each.value.language
  quality_profile = each.value.name

  lifecycle {
    destroy = false
  }
}

resource "sonarqube_permissions" "this" {
  for_each = local.access

  project_key = sonarqube_project.this[each.value.project].project
  group_name  = each.value.group
  permissions = local.tiers[each.value.tier]
}

# By tag, so that a team may have no project: the provider refuses a manual portfolio without one.
resource "sonarqube_portfolio" "this" {
  key            = "team-${var.name}"
  name           = "team-${var.name}"
  description    = "The projects of the team ${var.name}."
  visibility     = "private"
  selection_mode = "TAGS"
  tags           = ["team-${var.name}"]

  lifecycle {
    destroy = false

    # The provider replaces a portfolio when its visibility changes, and the old one is still there.
    ignore_changes = [visibility]
  }
}

check "what_the_apply_cannot_change" {
  assert {
    condition     = alltrue([for key, project in var.projects : sonarqube_project.this[key].name == project.name])
    error_message = "The provider cannot rename a project. Set sonar.projectName in the scanner, or set the name back: ${join(", ", [for key, project in var.projects : "${key} is \"${sonarqube_project.this[key].name}\"" if sonarqube_project.this[key].name != project.name])}."
  }
  assert {
    condition     = sonarqube_portfolio.this.visibility == "private"
    error_message = "The provider cannot change the visibility of the portfolio team-${var.name}: make it private in SonarQube."
  }
}
