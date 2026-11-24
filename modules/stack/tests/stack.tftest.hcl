# tofu test (from modules/stack, mise run modules:test): resources from the platform data and the
# resolved data files, one input per domain as modules/platform and modules/data output them. Plan
# only, against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  conventions = {
    permission_sets     = { reader = ["codeviewer", "user"], admin = ["admin"] }
    standard_groups     = { sonar-users = "reader", sonar-admins = "admin" }
    standard_tags       = ["Managed"]
    project_key_pattern = "^\\S+$"
  }
  instance = { settings = { "sonar.a" = "1" }, multi_settings = {}, field_settings = {}, secured_settings = ["x.secured"], new_code_period = null }
  alm = {
    gh     = { managed = true, url = "https://api.github.com", app_id = "1", client_id = "c" }
    legacy = { managed = false, url = null, app_id = null, client_id = null }
  }
  permission_template_name = "Default template"
  alm_secrets              = { gh = { client_secret = "s", private_key = "k" } }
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
    alm = { legacy = { managed = false, url = null, app_id = null, client_id = null } }
  }
  expect_failures = [var.projects]
}
