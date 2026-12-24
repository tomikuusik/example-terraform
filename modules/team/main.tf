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

  # On a public project everyone has codeviewer and user: SonarQube does not list them for a group, and refuses to take them away. When the
  # project becomes private, it gives both to every group. So the access has another key on a public project: OpenTofu ends the old access,
  # changes the project, and gives the new access. (replace_triggered_by cannot name the project of a group: it takes each.key only.)
  access = merge([
    for key, project in var.projects : {
      for group, tier in merge(
        project.access,
        { "${var.name}-ci" = "ci", "${var.name}-developers" = "developers" },
        ) : "${key}/${group}${project.public ? "/public" : ""}" => {
        project     = key
        group       = group
        permissions = setsubtract(local.tiers[tier], project.public ? ["codeviewer", "user"] : [])
      }
    }
  ]...)
}

resource "sonarqube_project" "this" {
  for_each = var.projects

  project    = each.key
  name       = each.value.name
  visibility = each.value.public ? "public" : "private"
  tags       = sort(distinct(concat(["team-${var.name}"], each.value.tags))) # sorted, because the provider compares a list

  # The import ID in imports/team.tf.example carries the same flag.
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

    # The provider reads "<gate>/<project>" back by its slashes.
    precondition {
      condition     = !strcontains(coalesce(each.value.gate, var.gate).name, "/")
      error_message = "The quality gate of ${each.key} has a / in its name: the apply would fail, and every plan after it. Rename it."
    }
  }
}

resource "sonarqube_qualityprofile_project_association" "this" {
  for_each = local.profiles

  project         = sonarqube_project.this[each.value.project].project
  language        = each.value.language
  quality_profile = each.value.name

  lifecycle {
    destroy = false

    precondition {
      condition     = !strcontains(each.value.name, "/")
      error_message = "The quality profile ${each.value.name} of ${each.value.project} has a / in its name: every apply would fail. Rename it."
    }
  }
}

resource "sonarqube_permissions" "this" {
  for_each = { for key, grant in local.access : key => grant if length(grant.permissions) > 0 }

  project_key = sonarqube_project.this[each.value.project].project
  group_name  = each.value.group
  permissions = each.value.permissions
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
