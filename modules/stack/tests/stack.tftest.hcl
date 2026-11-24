# tofu test (from modules/stack, mise run modules:test): gates, profiles, projects and views from the
# resolved data files, as modules/data outputs them. Plan only,
# against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  permission_template = "Default template"
  alm_keys            = ["gh", "legacy"]
  quality = {
    gates           = { strict = { name = "Strict", is_default = true, editors = { groups = ["ignored"] } } } # extra attributes are dropped
    profiles        = { "java/my-java" = { name = "My Java", language = "java" } }
    profile_editors = {}
  }
  projects = {
    "acme:a" = {
      key               = "acme:a", name = "A", visibility = "private", quality_gate = "Strict", quality_profiles = { java = "My Java" }
      settings          = {}, multi_settings = {}, field_settings = {}, user_permissions = {}, links = {}, main_branch = null, new_code_period = null
      binding           = { alm = "gh", repository = "acme/a" }
      group_permissions = { sonar-users = ["codeviewer", "user"] }, tags = ["team1"], team = "s1"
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
