mock_provider "sonarqube" {}

variables {
  permission_sets      = { reader = ["codeviewer", "user"] }
  standard_groups      = { sonar-users = "reader" }
  settings             = { "sonar.a" = "1", "sonar.b" = "2" }
  multi_settings       = {}
  field_settings       = {}
  secured_setting_keys = ["x.secured"]
  new_code_period      = null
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
  assert {
    condition     = length(sonarqube_new_code_periods.instance) == 0
    error_message = "new_code_period null: not managed"
  }
}

run "new_code_period" {
  command = plan
  variables {
    new_code_period = { type = "NUMBER_OF_DAYS", value = "30" }
  }
  assert {
    condition     = sonarqube_new_code_periods.instance[0].value == "30"
    error_message = "new_code_period set: managed"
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
    permission_sets = { reader = ["codeviewer", "user"], a = ["admin", "architectureadmin"] }
  }
  expect_failures = [var.permission_sets]
}

run "unknown_set" {
  command = plan
  variables {
    standard_groups = { g = "nope" }
  }
  expect_failures = [var.standard_groups]
}

run "mqr_mode" {
  command = plan
  variables {
    settings = { "sonar.multi-quality-mode.enabled" = "true" }
  }
  expect_failures = [var.settings]
}

run "setting_key" {
  command = plan
  variables {
    multi_settings = { "other.key" = ["x"] }
  }
  expect_failures = [var.multi_settings]
}

run "field_setting_key" {
  command = plan
  variables {
    field_settings = { "other.key" = [{ a = "b" }] }
  }
  expect_failures = [var.field_settings]
}

run "secured_key" {
  command = plan
  variables {
    secured_setting_keys = ["sonar.plain"]
    secured_settings     = { "sonar.plain" = "v" }
  }
  expect_failures = [var.secured_setting_keys]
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

run "alm_key_without_details" {
  command = plan
  variables {
    alm = { gh = { managed = true, url = null, app_id = null, client_id = null } }
  }
  expect_failures = [var.alm]
}

run "duplicate_setting_key" {
  command = plan
  variables {
    multi_settings = { "sonar.a" = ["x"] }
  }
  expect_failures = [var.settings]
}

run "missing_alm_secret" {
  command = plan
  variables {
    alm_secrets = {}
  }
  expect_failures = [sonarqube_alm_github.this]
}

run "optional_inputs_null" {
  command = plan
  variables {
    settings             = null
    multi_settings       = null
    field_settings       = null
    secured_setting_keys = null
    alm                  = null
    secured_settings     = null
    alm_secrets          = null
  }
  assert {
    condition     = length(sonarqube_setting.this) == 0 && length(sonarqube_secured_setting.this) == 0 && length(sonarqube_alm_github.this) == 0 && output.alm_keys == []
    error_message = "null: the empty default, nothing managed"
  }
}

run "project_key_pattern" {
  command = plan
  variables {
    project_key_pattern = "^[a-z"
  }
  expect_failures = [var.project_key_pattern]
}
