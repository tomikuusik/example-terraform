locals {
  group_roles = { for group, set in merge(var.conventions.standard_groups, var.group_roles) : group => set if !contains(var.exclude_standard_groups, group) }
  tags        = sort(distinct([for tag in concat(var.conventions.standard_tags, var.tags) : replace(lower(tag), "/[^a-z0-9._+#-]/", "-")]))

  # never listed on the project, so granting them would show as a change in every plan
  unlisted = concat(var.visibility == "public" ? ["codeviewer", "user"] : [], ["architectureadmin"])

  # an empty grant is not managed
  group_permissions = { for group, set in local.group_roles : group => sort(setsubtract(var.conventions.permission_sets[set], local.unlisted)) if length(setsubtract(var.conventions.permission_sets[set], local.unlisted)) > 0 }
  user_permissions  = { for user, set in var.user_roles : user => sort(setsubtract(var.conventions.permission_sets[set], local.unlisted)) if length(setsubtract(var.conventions.permission_sets[set], local.unlisted)) > 0 }
}

resource "sonarqube_project" "this" {
  project              = var.key
  name                 = var.name
  visibility           = var.visibility
  tags                 = local.tags
  retrieve_badge_token = false

  # sonarqube_setting is global only: project settings are inline blocks
  dynamic "setting" {
    for_each = var.settings
    content {
      key   = setting.key
      value = setting.value
    }
  }
  dynamic "setting" {
    for_each = var.multi_settings
    content {
      key    = setting.key
      values = setting.value
    }
  }
  dynamic "setting" {
    for_each = var.field_settings
    content {
      key          = setting.key
      field_values = setting.value
    }
  }

  lifecycle {
    prevent_destroy = true
    # a name change replaces the project, which prevent_destroy refuses
    ignore_changes = [name]
  }
}

resource "sonarqube_qualitygate_project_association" "this" {
  count      = var.quality_gate == null ? 0 : 1
  gatename   = var.quality_gate
  projectkey = sonarqube_project.this.project
}

resource "sonarqube_qualityprofile_project_association" "this" {
  for_each        = var.quality_profiles
  project         = sonarqube_project.this.project
  language        = each.key
  quality_profile = each.value
}

resource "sonarqube_permissions" "groups" {
  for_each    = local.group_permissions
  project_key = sonarqube_project.this.project
  group_name  = each.key
  permissions = each.value
}

resource "sonarqube_permissions" "users" {
  for_each    = local.user_permissions
  project_key = sonarqube_project.this.project
  login_name  = each.key
  permissions = each.value

  lifecycle {
    precondition {
      # provider 0.16.30 cannot read such a grant back
      condition     = lower(each.key) == each.key
      error_message = "Project ${var.key}: user '${each.key}': logins with upper-case letters cannot be managed (provider bug); grant it through a group."
    }
  }
}

resource "sonarqube_project_links" "this" {
  for_each    = var.links
  project_key = sonarqube_project.this.project
  name        = each.key
  url         = each.value

  lifecycle {
    precondition {
      # SonarQube types a link by its lower-cased name and refuses to delete built-in types
      condition     = !contains(["homepage", "ci", "issue", "scm", "scm_dev"], lower(each.key))
      error_message = "Project ${var.key}: link '${each.key}' is a built-in link type, set by the scanner (sonar.links.*); remove it from the file (README \"Stop managing built-in project links\")."
    }
  }
}

resource "sonarqube_project_main_branch" "this" {
  count   = var.main_branch == null ? 0 : 1
  project = sonarqube_project.this.project
  name    = var.main_branch
}

resource "sonarqube_new_code_periods" "this" {
  count      = var.new_code_period == null ? 0 : 1
  project    = sonarqube_project.this.project
  type       = var.new_code_period.type
  value      = var.new_code_period.value
  depends_on = [sonarqube_project_main_branch.this]
}

resource "sonarqube_github_binding" "this" {
  count                   = var.binding == null ? 0 : 1
  alm_setting             = var.binding.alm
  project                 = sonarqube_project.this.project
  repository              = var.binding.repository
  monorepo                = var.binding.monorepo ? "true" : "false"
  summary_comment_enabled = var.binding.summary_comment_enabled == null ? null : tostring(var.binding.summary_comment_enabled)
}
