# tofu test (from modules/platform, mise run modules:test): the platform data (set here instead of the
# defaults) after an environment's overlay, and the instance-wide resources; data the API would refuse
# fails the plan. Plan only, against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  permission_template_name = "Default template"
  secured_settings         = { "x.secured" = "v", "y.secured" = "v" }
  alm_secrets              = { gh = { client_secret = "s", private_key = "k" }, gh2 = { client_secret = "s", private_key = "k" } }
  conventions = {
    permission_sets = { reader = ["codeviewer", "user"] }
    standard_groups = { sonar-users = "reader" }
  }
  instance = { settings = { "sonar.a" = "1", "sonar.b" = "2" }, multi_settings = { "sonar.m" = ["x"] }, secured_settings = ["x.secured"] }
  alm = {
    gh     = { url = "https://api.github.com", app_id = "1", client_id = "c" }
    legacy = { managed = false }
  }
}

run "defaults" {
  command = plan
  assert {
    condition     = output.conventions.project_key_pattern == "^\\S+$" && length(output.conventions.standard_tags) == 0
    error_message = "the types fill in the optional fields"
  }
  assert {
    condition     = jsonencode(output.instance.settings) == jsonencode({ "sonar.a" = "1", "sonar.b" = "2" }) && length(output.instance.field_settings) == 0 && output.instance.new_code_period == null
    error_message = "no overlay: the platform data as is: ${jsonencode(output.instance)}"
  }
  assert {
    condition     = output.alm.gh.managed && !output.alm.legacy.managed && output.alm.legacy.url == null
    error_message = "managed defaults to true: ${jsonencode(output.alm)}"
  }
}

run "overlay" {
  command = plan
  variables {
    overlay = {
      instance = { settings = { "sonar.b" = null, "sonar.c" = "3" }, secured_settings = ["y.secured"] }
      alm      = { gh = null, gh2 = { url = "https://ghe.example.com/api/v3", app_id = "2", client_id = "d" }, gh3 = { managed = false } }
    }
  }
  assert {
    condition     = jsonencode(output.instance.settings) == jsonencode({ "sonar.a" = "1", "sonar.c" = "3" }) && jsonencode(output.instance.multi_settings) == jsonencode({ "sonar.m" = ["x"] })
    error_message = "maps merge per key, null removes: ${jsonencode(output.instance)}"
  }
  assert {
    condition     = output.instance.secured_settings == tolist(["y.secured"])
    error_message = "lists replace"
  }
  assert {
    condition     = keys(output.alm) == ["gh2", "gh3", "legacy"] && !output.alm.gh3.managed
    error_message = "alm: null removes, a new key adds, a key-only one is kept: ${jsonencode(output.alm)}"
  }
}

run "architectureadmin" {
  command = plan
  variables {
    conventions = { permission_sets = { a = ["admin", "architectureadmin"] }, standard_groups = {} }
  }
  expect_failures = [var.conventions]
}

run "unknown_set" {
  command = plan
  variables {
    conventions = { permission_sets = {}, standard_groups = { g = "nope" } }
  }
  expect_failures = [var.conventions]
}

run "mqr_mode" {
  command = plan
  variables {
    overlay = { instance = { settings = { "sonar.multi-quality-mode.enabled" = "true" } } }
  }
  expect_failures = [var.overlay]
}

run "setting_key" {
  command = plan
  variables {
    overlay = { instance = { multi_settings = { "other.key" = ["x"] } } }
  }
  expect_failures = [var.overlay]
}

run "setting_key_in_platform_data" {
  command = plan
  variables {
    instance = { settings = { "other.key" = "x" } }
  }
  expect_failures = [var.overlay]
}

run "secured_key" {
  command = plan
  variables {
    overlay = { instance = { secured_settings = ["sonar.plain"] } }
  }
  expect_failures = [var.overlay]
}

run "alm_managed_without_url" {
  command = plan
  variables {
    overlay = { alm = { gh = { app_id = "1", client_id = "c" } } }
  }
  expect_failures = [var.overlay]
}

run "alm_key_only_with_url" {
  command = plan
  variables {
    overlay = { alm = { gh = { managed = false, url = "https://api.github.com" } } }
  }
  expect_failures = [var.overlay]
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
