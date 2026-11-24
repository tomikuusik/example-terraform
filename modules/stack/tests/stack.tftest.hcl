# tofu test (from modules/stack, mise run modules:test): gates, profiles, projects and views from the
# conventions and the resolved data files, as modules/platform and modules/data output them. Plan only,
# against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  conventions = {
    permission_sets     = { reader = ["codeviewer", "user"], admin = ["admin"] }
    standard_groups     = { sonar-users = "reader", sonar-admins = "admin" }
    standard_tags       = ["Managed"]
    project_key_pattern = "^\\S+$"
  }
  permission_template = "Default template"
  alm_keys            = ["gh", "legacy"]
  quality = {
    gates           = { strict = { name = "Strict", is_default = true, editors = { groups = ["ignored"] } } } # extra attributes are dropped
    profiles        = { "java/my-java" = { name = "My Java", language = "java" } }
    profile_editors = {}
  }
  projects = {
    "acme:a" = {
      key         = "acme:a", name = "A", visibility = "private", quality_gate = "strict", quality_profiles = { java = "my-java" }
      settings    = {}, multi_settings = {}, field_settings = {}, user_roles = {}, links = {}, main_branch = null, new_code_period = null
      binding     = { alm = "gh", repository = "acme/a" }
      group_roles = { sonar-admins = "reader" }, tags = ["team1"], exclude_standard_groups = [], team = "s1"
    }
  }
  views = { applications = { app = { name = "App", projects = ["acme:a"] } }, portfolios = {} }
}

run "resources" {
  command = plan

  assert {
    condition     = keys(sonarqube_application.this) == ["app"] && keys(output.projects) == ["acme:a"]
    error_message = "no edition gating: configured views are planned"
  }
  assert {
    condition     = output.quality_gate_names == { strict = "Strict" } && output.quality_profile_names == { "java/my-java" = "My Java" }
    error_message = "slugs map to the names of the created gates and profiles"
  }
}


run "standard_groups_and_tags" {
  command = plan

  assert {
    condition     = output.projects_resolved["acme:a"].group_roles == tomap({ sonar-users = "reader", sonar-admins = "reader" })
    error_message = "standard groups are the lowest layer, the project's role wins: ${jsonencode(output.projects_resolved["acme:a"].group_roles)}"
  }
  assert {
    condition     = output.projects_resolved["acme:a"].tags == tolist(["managed", "team1"])
    error_message = "standard tags normalized and added: ${jsonencode(output.projects_resolved["acme:a"].tags)}"
  }
}

run "unknown_binding_alm" {
  command = plan
  variables {
    alm_keys = ["legacy"]
  }
  expect_failures = [var.projects]
}
