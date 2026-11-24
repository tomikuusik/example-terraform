# tofu test (from modules/stack, mise run modules:test): resources from resolved data, one input per
# domain as modules/data outputs it. Plan only, against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  permission_template_name = "Default template"
  alm_secrets              = { gh = { client_secret = "s", private_key = "k" } }
  conventions = {
    permission_sets     = { reader = ["codeviewer", "user"] }
    standard_groups     = { sonar-users = "reader" }
    standard_tags       = []
    project_key_pattern = "^\\S+$"
  }
  instance = { settings = { "sonar.a" = "1" }, multi_settings = {}, field_settings = {}, secured_settings = ["x.secured"], new_code_period = null }
  alm = {
    gh     = { managed = true, url = "https://api.github.com", app_id = "1", client_id = "c" }
    legacy = { managed = false, url = null, app_id = null, client_id = null }
  }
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
      group_roles = { sonar-users = "reader" }, tags = [], exclude_standard_groups = [], team = "s1"
    }
  }
  views            = { applications = { app = { name = "App", projects = ["acme:a"] } }, portfolios = {} }
  secured_settings = { "x.secured" = "v" }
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
  assert {
    condition     = keys(sonarqube_alm_github.this) == ["gh"] && output.alm_keys == ["gh", "legacy"]
    error_message = "key-only: not created, bindings may name it: ${jsonencode(output.alm_keys)}"
  }
}

run "missing_secret" {
  command = plan
  variables {
    secured_settings = {}
  }
  expect_failures = [sonarqube_secured_setting.this]
}

