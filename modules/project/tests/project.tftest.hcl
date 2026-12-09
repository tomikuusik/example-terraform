mock_provider "sonarqube" {}

variables {
  key  = "acme:a"
  name = "A"
  conventions = {
    permission_sets = { reader = ["codeviewer", "user"], admin = ["admin", "architectureadmin"] }
    standard_groups = { sonar-users = "reader", sonar-admins = "admin" }
    standard_tags   = ["Managed"]
    key_pattern     = "^acme:\\S+$"
    alm_keys        = ["gh"]
  }
  group_roles = { "Team X" = "reader" }
  user_roles  = { alice = "reader" }
  tags        = ["team1", "Service 1"]
}

run "conventions" {
  command = plan
  assert {
    condition     = jsonencode(output.resolved.group_permissions) == jsonencode({ "Team X" = ["codeviewer", "user"], sonar-admins = ["admin"], sonar-users = ["codeviewer", "user"] })
    error_message = "standard groups as the lowest layer, sets as permissions, architectureadmin left out: ${jsonencode(output.resolved.group_permissions)}"
  }
  assert {
    condition     = sonarqube_permissions.users["alice"].permissions == toset(["codeviewer", "user"])
    error_message = "user roles as permissions"
  }
  assert {
    condition     = output.resolved.tags == tolist(["managed", "service-1", "team1"])
    error_message = "standard tags added, normalised, sorted: ${jsonencode(output.resolved.tags)}"
  }
}

run "project_roles" {
  command = plan
  variables {
    visibility              = "public"
    group_roles             = { sonar-users = "admin", "Team X" = "reader" }
    exclude_standard_groups = ["sonar-admins"]
  }
  assert {
    condition     = jsonencode(output.resolved.group_permissions) == jsonencode({ sonar-users = ["admin"] })
    error_message = "the project's role wins, excluded groups go, public: codeviewer/user left out: ${jsonencode(output.resolved.group_permissions)}"
  }
  assert {
    condition     = length(output.resolved.user_permissions) == 0 && !contains(keys(output.resolved.group_roles), "sonar-admins")
    error_message = "an empty grant is not managed: ${jsonencode(output.resolved)}"
  }
}

run "unknown_set" {
  command = plan
  variables {
    group_roles = { "Team X" = "developr" }
  }
  expect_failures = [var.group_roles]
}

run "unknown_user_set" {
  command = plan
  variables {
    user_roles = { alice = "developr" }
  }
  expect_failures = [var.user_roles]
}

run "exclude_non_standard" {
  command = plan
  variables {
    exclude_standard_groups = ["Team X"]
  }
  expect_failures = [var.exclude_standard_groups]
}

run "key_pattern" {
  command = plan
  variables {
    key = "other:a"
  }
  expect_failures = [var.key]
}

run "unknown_binding_alm" {
  command = plan
  variables {
    binding = { alm = "nope", repository = "acme/a" }
  }
  expect_failures = [var.binding]
}

run "custom_link" {
  command = plan
  variables {
    links = { Runbook = "https://x", "scm-dev" = "https://y" }
  }
}

run "built_in_link" {
  command = plan
  variables {
    links = { Homepage = "https://x", CI = "https://y", issue = "https://z", Scm = "https://s", SCM_DEV = "https://d" }
  }
  expect_failures = [sonarqube_project_links.this]
}

run "binding" {
  command = plan
  variables {
    binding = { alm = "gh", repository = "acme/a" }
  }
  assert {
    condition     = length(sonarqube_github_binding.this) == 1
    error_message = "the binding is not planned"
  }
}

run "null_means_default" {
  command = plan
  variables {
    visibility = null
    tags       = null
  }
  assert {
    condition     = sonarqube_project.this.visibility == "private" && output.resolved.tags == tolist(["managed"])
    error_message = "a null from the data files falls back to the default"
  }
}

run "visibility" {
  command = plan
  variables {
    visibility = "internal"
  }
  expect_failures = [var.visibility]
}

run "setting_key" {
  command = plan
  variables {
    settings       = { "sonar.a" = "1", "other.b" = "2" }
    multi_settings = { "sonar.a" = ["1"] }
  }
  expect_failures = [var.settings]
}

run "new_code_period_type" {
  command = plan
  variables {
    new_code_period = { type = "DAYS", value = "30" }
  }
  expect_failures = [var.new_code_period]
}

run "upper_case_login" {
  command = plan
  variables {
    user_roles = { Alice = "reader" }
  }
  expect_failures = [var.user_roles]
}

run "binding_repository" {
  command = plan
  variables {
    binding = { alm = "gh", repository = "acme" }
  }
  expect_failures = [var.binding]
}

run "cleanup_exempt" {
  command = plan
  variables {
    cleanup_exempt = "audit"
  }
  expect_failures = [var.cleanup_exempt]
}

run "cleanup_exempt_date" {
  command = plan
  variables {
    cleanup_exempt = "audit until 2026-02-30"
  }
  expect_failures = [var.cleanup_exempt]
}

run "name_empty" {
  command = plan
  variables {
    name = ""
  }
  expect_failures = [var.name]
}

run "tag_empty" {
  command = plan
  variables {
    tags = ["team1", " - "]
  }
  expect_failures = [var.tags]
}

run "profile_null" {
  command = plan
  variables {
    quality_profiles = { java = null }
  }
  expect_failures = [var.quality_profiles]
}

run "multi_setting_key" {
  command = plan
  variables {
    multi_settings = { "other.a" = ["1"] }
  }
  expect_failures = [var.multi_settings]
}

run "field_setting_key" {
  command = plan
  variables {
    field_settings = { "other.a" = [{ a = "1" }] }
  }
  expect_failures = [var.field_settings]
}

run "link_url" {
  command = plan
  variables {
    links = { Runbook = "wiki/runbook" }
  }
  expect_failures = [var.links]
}

run "link_name" {
  command = plan
  variables {
    links = { " " = "https://x" }
  }
  expect_failures = [var.links]
}

run "new_code_period_values" {
  command = plan
  variables {
    new_code_period = { type = "PREVIOUS_VERSION" }
  }
  assert {
    condition     = sonarqube_new_code_periods.this[0].type == "PREVIOUS_VERSION"
    error_message = "PREVIOUS_VERSION takes no value"
  }
}

run "new_code_period_days" {
  command = plan
  variables {
    new_code_period = { type = "NUMBER_OF_DAYS", value = "thirty" }
  }
  expect_failures = [var.new_code_period]
}

run "new_code_period_branch" {
  command = plan
  variables {
    new_code_period = { type = "REFERENCE_BRANCH" }
  }
  expect_failures = [var.new_code_period]
}

run "new_code_period_previous_version_value" {
  command = plan
  variables {
    new_code_period = { type = "PREVIOUS_VERSION", value = "1.0" }
  }
  expect_failures = [var.new_code_period]
}

run "created" {
  variables {
    prevent_destroy = false
  }
}

run "unchanged_after_apply" {
  command = plan
  variables {
    prevent_destroy = false
  }
}

run "name_changed_after_apply" {
  command = plan
  variables {
    prevent_destroy = false
    name            = "B"
  }
  expect_failures = [check.creation_only_inputs]
}

run "gate_slash" {
  command = plan
  variables {
    quality_gate = "Team A/B"
  }
  expect_failures = [var.quality_gate]
}

run "profile_slash" {
  command = plan
  variables {
    quality_profiles = { java = "Foo XX/YYY" }
  }
  expect_failures = [var.quality_profiles]
}
