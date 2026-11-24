# tofu test (from modules/platform, mise run modules:test): the checks of the platform data and the
# instance-wide resources. Plan only, against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  conventions = {
    permission_sets     = { reader = ["codeviewer", "user"] }
    standard_groups     = { sonar-users = "reader" }
    standard_tags       = []
    project_key_pattern = "^\\S+$"
  }
  instance = { settings = { "sonar.a" = "1", "sonar.b" = "2" }, multi_settings = {}, field_settings = {}, secured_settings = ["x.secured"], new_code_period = null }
  alm = {
    gh     = { managed = true, url = "https://api.github.com", app_id = "1", client_id = "c" }
    legacy = { managed = false, url = null, app_id = null, client_id = null }
  }
  permission_template_name = "Default template"
  secured_settings         = { "x.secured" = "v" }
  alm_secrets              = { gh = { client_secret = "s", private_key = "k" } }
}

run "resources" {
  command = plan
  assert {
    condition     = keys(sonarqube_permissions.template) == ["sonar-users"] && keys(sonarqube_setting.this) == ["sonar.a", "sonar.b"] && keys(sonarqube_secured_setting.this) == ["x.secured"]
    error_message = "template grants per standard group, settings, secured settings"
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

run "architectureadmin" {
  command = plan
  variables {
    conventions = { permission_sets = { a = ["admin", "architectureadmin"] }, standard_groups = {}, standard_tags = [], project_key_pattern = "^\\S+$" }
  }
  expect_failures = [var.conventions]
}

run "unknown_set" {
  command = plan
  variables {
    conventions = { permission_sets = {}, standard_groups = { g = "nope" }, standard_tags = [], project_key_pattern = "^\\S+$" }
  }
  expect_failures = [var.conventions]
}

run "mqr_mode" {
  command = plan
  variables {
    instance = { settings = { "sonar.multi-quality-mode.enabled" = "true" }, multi_settings = {}, field_settings = {}, secured_settings = [], new_code_period = null }
  }
  expect_failures = [var.instance]
}

run "setting_key" {
  command = plan
  variables {
    instance = { settings = {}, multi_settings = { "other.key" = ["x"] }, field_settings = {}, secured_settings = [], new_code_period = null }
  }
  expect_failures = [var.instance]
}

run "secured_key" {
  command = plan
  variables {
    instance         = { settings = {}, multi_settings = {}, field_settings = {}, secured_settings = ["sonar.plain"], new_code_period = null }
    secured_settings = { "sonar.plain" = "v" }
  }
  expect_failures = [var.instance]
}

run "alm_managed_without_url" {
  command = plan
  variables {
    alm = { gh = { managed = true, url = null, app_id = "1", client_id = "c" } }
  }
  expect_failures = [var.alm]
}

run "alm_key_only_with_url" {
  command = plan
  variables {
    alm = { gh = { managed = false, url = "https://api.github.com", app_id = null, client_id = null } }
  }
  expect_failures = [var.alm]
}

# A key from the shared defaults that the environment's overlay did not fill in.
run "alm_key_without_details" {
  command = plan
  variables {
    alm = { gh = { managed = true, url = null, app_id = null, client_id = null } }
  }
  expect_failures = [var.alm]
}
