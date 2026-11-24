# What modules/stack creates. Every check on the data files and options is here, so a bad value
# stops the plan before any resource is evaluated.
output "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern."
  value       = local.conventions

  precondition {
    # SonarQube 26.11 also lists architectureadmin, but its permissions API never grants it.
    condition     = alltrue([for p in flatten(values(local.conventions.permission_sets)) : contains(["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"], p)])
    error_message = "permission_sets may only use admin, codeviewer, issueadmin, scan, securityhotspotadmin, user."
  }
  precondition {
    condition     = alltrue([for set in values(local.conventions.standard_groups) : contains(keys(local.conventions.permission_sets), set)])
    error_message = "standard_groups must name permission sets from permission_sets."
  }
}

output "instance" {
  description = "Global settings, secured setting keys and new-code period, after this environment's overlay."
  value       = local.instance

  precondition {
    condition     = alltrue([for k in concat(keys(local.instance.settings), keys(local.instance.multi_settings), keys(local.instance.field_settings)) : can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
  precondition {
    # api/settings/set (the provider) refuses it: "use the API v2".
    condition     = !contains(keys(local.instance.settings), "sonar.multi-quality-mode.enabled")
    error_message = "sonar.multi-quality-mode.enabled (MQR mode) can only be set through API v2: set it in the UI."
  }
  precondition {
    condition     = alltrue([for k in local.instance.secured_settings : endswith(k, ".secured")])
    error_message = "secured_settings lists keys ending in .secured."
  }
}

output "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }, after the overlay."
  value       = local.alm

  precondition {
    condition     = alltrue([for v in local.alm : v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null])
    error_message = "A GitHub integration has url, app_id and client_id, or only managed = false."
  }
}

output "quality_gates" {
  description = "Gate slug => decoded config/quality_gates/<slug>.yaml."
  value       = local.by_file.quality_gates

  precondition {
    # 0 = a built-in gate ("Sonar way") stays the default.
    condition     = length([for g in local.by_file.quality_gates : g if try(g.is_default, false)]) <= 1
    error_message = "At most one quality gate may have is_default: true."
  }
}

output "profiles" {
  description = "\"<language>/<slug>\" => decoded config/quality_profiles/<language>/<slug>.yaml."
  value       = local.profiles
}

output "profile_editors" {
  description = "\"<profile>|<group:|user:><name>\" => { profile, group, user }: who may edit a profile's rules."
  value       = local.profile_editors
}

output "projects" {
  description = "Final merged config per project (slugs, before name lookup)."
  value       = local.projects

  precondition {
    condition     = length(local.duplicate_keys) == 0
    error_message = "Duplicate project keys: ${jsonencode(local.duplicate_keys)}"
  }
  precondition {
    condition     = length(local.unknown_refs) == 0
    error_message = "Unknown references: ${join("; ", local.unknown_refs)}"
  }
  precondition {
    condition     = length(local.unknown_selectors) == 0
    error_message = "exclude_projects / project_overrides name keys no project file has: ${join(", ", local.unknown_selectors)}."
  }
}

output "views" {
  description = "applications / portfolios => key => decoded file, without excluded projects."
  value       = local.views
}
