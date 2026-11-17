locals {
  # Standard groups arrive through group_roles (factory data_merges); a project may opt out of some.
  group_roles = {
    for group, set in var.config.group_roles : group => set
    if !contains(var.config.exclude_standard_groups, group)
  }
}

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

  lifecycle {
    prevent_destroy = true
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
  for_each    = local.group_roles
  project_key = sonarqube_project.this.project
  group_name  = each.key
  permissions = lookup(var.conventions.permission_sets, each.value, [])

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
  for_each    = var.config.user_roles
  project_key = sonarqube_project.this.project
  login_name  = each.key
  permissions = lookup(var.conventions.permission_sets, each.value, [])

  lifecycle {
    precondition {
      condition     = contains(keys(var.conventions.permission_sets), each.value)
      error_message = "Project ${var.config.key}: user '${each.key}' uses unknown permission set '${each.value}'. Known: ${join(", ", keys(var.conventions.permission_sets))}."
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

# ---------------------------------------------------------------- repository binding (Developer edition+)
# One resource type per platform; the factory only passes a binding when the edition supports it.
resource "sonarqube_github_binding" "this" {
  count                   = try(var.config.binding.alm_type, "") == "github" ? 1 : 0
  alm_setting             = var.config.binding.alm
  project                 = sonarqube_project.this.project
  repository              = var.config.binding.repository
  monorepo                = var.config.binding.monorepo ? "true" : "false"
  summary_comment_enabled = var.config.binding.summary_comment_enabled == null ? null : tostring(var.config.binding.summary_comment_enabled)
}

resource "sonarqube_gitlab_binding" "this" {
  count       = try(var.config.binding.alm_type, "") == "gitlab" ? 1 : 0
  alm_setting = var.config.binding.alm
  project     = sonarqube_project.this.project
  repository  = var.config.binding.repository
  monorepo    = var.config.binding.monorepo ? "true" : "false"
}

resource "sonarqube_azure_binding" "this" {
  count           = try(var.config.binding.alm_type, "") == "azure" ? 1 : 0
  alm_setting     = var.config.binding.alm
  project         = sonarqube_project.this.project
  project_name    = var.config.binding.project_name
  repository_name = var.config.binding.repository
  monorepo        = var.config.binding.monorepo
}

resource "sonarqube_bitbucket_binding" "this" {
  count       = try(var.config.binding.alm_type, "") == "bitbucket" ? 1 : 0
  alm_setting = var.config.binding.alm
  project     = sonarqube_project.this.project
  repository  = var.config.binding.repository
  slug        = var.config.binding.slug
  monorepo    = var.config.binding.monorepo ? "true" : "false"
}
