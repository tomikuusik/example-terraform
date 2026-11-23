# tofu test (from modules/platform, mise run modules:test): platform data the API would refuse
# fails the plan. Mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  permission_template_name = "Default template"
  quality_gates            = {}
  quality_profiles         = {}
  conventions = {
    permission_sets = { reader = ["codeviewer", "user"] }
    standard_groups = { sonar-users = "reader" }
    standard_tags   = []
  }
  instance         = { settings = { "sonar.a" = "1" }, secured_settings = ["sonar.x.secured"] }
  secured_settings = { "sonar.x.secured" = "v" }
}

run "valid" {
  command = plan
}

run "architectureadmin" {
  command = plan
  variables {
    conventions = { permission_sets = { a = ["admin", "architectureadmin"] }, standard_groups = {}, standard_tags = [] }
  }
  expect_failures = [var.conventions]
}

run "unknown_set" {
  command = plan
  variables {
    conventions = { permission_sets = {}, standard_groups = { g = "nope" }, standard_tags = [] }
  }
  expect_failures = [var.conventions]
}

run "mqr_mode" {
  command = plan
  variables {
    instance = { settings = { "sonar.multi-quality-mode.enabled" = "true" } }
  }
  expect_failures = [var.instance]
}

run "setting_key" {
  command = plan
  variables {
    instance = { multi_settings = { "other.key" = ["x"] } }
  }
  expect_failures = [var.instance]
}

run "secured_key" {
  command = plan
  variables {
    instance = { secured_settings = ["sonar.plain"] }
  }
  expect_failures = [var.instance]
}

run "alm_key_only" {
  command = plan
  variables {
    alm         = { gh = { url = "https://api.github.com", app_id = "1", client_id = "c" }, legacy = { managed = false } }
    alm_secrets = { gh = { client_secret = "s", private_key = "k" } }
  }
  assert {
    condition     = keys(sonarqube_alm_github.this) == ["gh"] && output.alm_keys == ["gh", "legacy"]
    error_message = "key-only: not created, bindings may name it: ${jsonencode(output.alm_keys)}"
  }
}

run "alm_managed_without_url" {
  command = plan
  variables {
    alm = { gh = { app_id = "1", client_id = "c" } }
  }
  expect_failures = [var.alm]
}

run "alm_key_only_with_url" {
  command = plan
  variables {
    alm = { gh = { managed = false, url = "https://api.github.com" } }
  }
  expect_failures = [var.alm]
}
