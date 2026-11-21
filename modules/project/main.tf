resource "sonarqube_project" "this" {
  project    = var.config.key
  name       = var.config.name
  visibility = var.config.visibility
  tags       = var.config.tags
  # Keeps the badge token (a credential) out of state and needs no extra permission.
  retrieve_badge_token = false

  # sonarqube_setting has no project/component argument in the provider (global only),
  # so project-scoped settings use the inline block of sonarqube_project.
  dynamic "setting" {
    for_each = var.config.settings
    content {
      key   = setting.key
      value = setting.value
    }
  }
  dynamic "setting" {
    for_each = var.config.multi_settings
    content {
      key    = setting.key
      values = setting.value
    }
  }
  dynamic "setting" {
    for_each = var.config.field_settings
    content {
      key          = setting.key
      field_values = setting.value
    }
  }

  lifecycle {
    prevent_destroy = true
    # The provider replaces a project on a name change, which prevent_destroy refuses: set at creation only.
    ignore_changes = [name]
  }
}

resource "sonarqube_qualitygate_project_association" "this" {
  count      = var.config.quality_gate == null ? 0 : 1
  gatename   = var.config.quality_gate
  projectkey = sonarqube_project.this.project
}

resource "sonarqube_qualityprofile_project_association" "this" {
  for_each        = var.config.quality_profiles
  project         = sonarqube_project.this.project
  language        = each.key
  quality_profile = each.value
}

resource "sonarqube_permissions" "groups" {
  for_each    = { for g, set in local.group_roles : g => set if length(local.group_permissions[g]) > 0 }
  project_key = sonarqube_project.this.project
  group_name  = each.key
  permissions = local.group_permissions[each.key]

  lifecycle {
    precondition {
      condition     = contains(keys(var.conventions.permission_sets), each.value)
      error_message = "Project ${var.config.key}: group '${each.key}' uses unknown permission set '${each.value}'. Known: ${join(", ", keys(var.conventions.permission_sets))}."
    }
    precondition {
      condition     = alltrue([for g in var.config.exclude_standard_groups : contains(keys(var.conventions.standard_groups), g)])
      error_message = "Project ${var.config.key}: exclude_standard_groups may only list standard groups (${join(", ", keys(var.conventions.standard_groups))})."
    }
  }
}

resource "sonarqube_permissions" "users" {
  for_each    = { for u, set in var.config.user_roles : u => set if length(local.user_permissions[u]) > 0 }
  project_key = sonarqube_project.this.project
  login_name  = each.key
  permissions = local.user_permissions[each.key]

  lifecycle {
    precondition {
      condition     = contains(keys(var.conventions.permission_sets), each.value)
      error_message = "Project ${var.config.key}: user '${each.key}' uses unknown permission set '${each.value}'. Known: ${join(", ", keys(var.conventions.permission_sets))}."
    }
    precondition {
      # Provider 0.16.30 cannot read such a grant back: every apply would create it and fail.
      condition     = lower(each.key) == each.key
      error_message = "Project ${var.config.key}: user '${each.key}': logins with upper-case letters cannot be managed (provider bug); grant it through a group."
    }
  }
}

resource "sonarqube_project_links" "this" {
  for_each    = var.config.links
  project_key = sonarqube_project.this.project
  name        = each.key
  url         = each.value
}

resource "sonarqube_project_main_branch" "this" {
  count   = var.config.main_branch == null ? 0 : 1
  project = sonarqube_project.this.project
  name    = var.config.main_branch
}

resource "sonarqube_new_code_periods" "this" {
  count   = var.config.new_code_period == null ? 0 : 1
  project = sonarqube_project.this.project
  type    = var.config.new_code_period.type
  value   = var.config.new_code_period.value
  # REFERENCE_BRANCH may point at the renamed main branch.
  depends_on = [sonarqube_project_main_branch.this]
}

# ---------------------------------------------------------------- GitHub repository binding (Developer edition+)
# The factory only passes a binding when the edition supports it.
resource "sonarqube_github_binding" "this" {
  count                   = var.config.binding == null ? 0 : 1
  alm_setting             = var.config.binding.alm
  project                 = sonarqube_project.this.project
  repository              = var.config.binding.repository
  monorepo                = var.config.binding.monorepo ? "true" : "false"
  summary_comment_enabled = var.config.binding.summary_comment_enabled == null ? null : tostring(var.config.binding.summary_comment_enabled)
}
