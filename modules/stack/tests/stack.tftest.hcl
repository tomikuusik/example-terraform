# tofu test (from modules/stack, mise run modules:test): an environment with an overlay, an extra,
# an excluded and an overridden project; platform data the API would refuse fails the plan.
# Plan only, against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  data_dir                 = "tests/data"
  permission_template_name = "Default template"
  platform = {
    conventions = {
      permission_sets = { reader = ["codeviewer", "user"] }
      standard_groups = { sonar-users = "reader" }
      standard_tags   = ["managed"]
    }
    instance = {
      settings         = { "sonar.a" = "1", "sonar.b" = "2" }
      multi_settings   = { "sonar.m" = ["x"] }
      secured_settings = []
    }
    alm = {
      gh = { url = "https://api.github.com", app_id = "1", client_id = "c" }
    }
  }
  alm_secrets = { gh = { client_secret = "s", private_key = "k" }, gh2 = { client_secret = "s", private_key = "k" } }
}

run "main_without_overlay" {
  command = plan

  assert {
    condition     = keys(output.projects_resolved) == ["acme:a", "acme:b", "acme:gone"]
    error_message = "only projects/: ${jsonencode(keys(output.projects_resolved))}"
  }
  assert {
    condition     = output.projects_resolved["acme:a"].quality_gate == "strict" && output.projects_resolved["acme:a"].tags == tolist(["managed", "service-1", "team1"])
    error_message = "team defaults, standard and property tags: ${jsonencode(output.projects_resolved["acme:a"])}"
  }
  assert {
    condition     = output.instance.settings == { "sonar.a" = "1", "sonar.b" = "2" }
    error_message = "no overlay: the platform data as is"
  }
}

run "environment" {
  command = plan

  variables {
    overlay = {
      instance = { settings = { "sonar.b" = null, "sonar.c" = "3" }, secured_settings = ["x.secured"] }
      alm      = { gh = null, gh2 = { url = "https://ghe.example.com/api/v3", app_id = "2", client_id = "d" }, gh3 = { managed = false } }
    }
    secured_settings    = { "x.secured" = "v" }
    extra_projects_dirs = ["tests/data/extra"]
    exclude_projects    = ["acme:gone"]
    project_overrides   = { "acme:b" = { quality_gate = "relaxed", name = "B (test)" } }
  }

  assert {
    condition     = keys(output.projects_resolved) == ["acme:a", "acme:b", "acme:extra"]
    error_message = "extra in, excluded out: ${jsonencode(keys(output.projects_resolved))}"
  }
  assert {
    condition     = output.projects_resolved["acme:b"].quality_gate == "relaxed" && output.projects_resolved["acme:b"].name == "B (test)"
    error_message = "the override wins over team defaults and the file: ${jsonencode(output.projects_resolved["acme:b"])}"
  }
  assert {
    condition     = output.projects_resolved["acme:extra"].team == "s2" && output.projects_resolved["acme:extra"].quality_profiles == { java = "my-java" }
    error_message = "the extra project keeps its own folder: ${jsonencode(output.projects_resolved["acme:extra"])}"
  }
  assert {
    condition     = output.instance.settings == { "sonar.a" = "1", "sonar.c" = "3" } && jsonencode(output.instance.multi_settings) == jsonencode({ "sonar.m" = ["x"] })
    error_message = "maps merge per key, null removes: ${jsonencode(output.instance)}"
  }
  assert {
    condition     = output.instance.secured_settings == tolist(["x.secured"])
    error_message = "lists replace"
  }
  assert {
    condition     = jsonencode(output.alm_keys) == jsonencode(["gh2", "gh3"])
    error_message = "alm: null removes, a new key adds, a key-only one is kept"
  }
}

run "unknown_key" {
  command = plan

  variables {
    exclude_projects = ["acme:nope"]
  }
  expect_failures = [output.projects_resolved]
}

run "unknown_override_field" {
  command = plan

  variables {
    project_overrides = { "acme:b" = { quality_gatee = "relaxed" } }
  }
  expect_failures = [var.project_overrides]
}

# tests/data/config/applications/app.yaml lists acme:gone: excluding it must not fail the plan ("Invalid index").
run "exclude_listed_in_view" {
  command = plan

  variables {
    exclude_projects = ["acme:gone"]
  }
}

run "bindings_and_views_always_applied" {
  command = plan

  assert {
    condition     = keys(sonarqube_application.this) == ["app"] && length(module.project["acme:a"].key) > 0
    error_message = "no edition gating: configured views are planned"
  }
}

run "architectureadmin" {
  command = plan
  variables {
    platform = {
      conventions = { permission_sets = { a = ["admin", "architectureadmin"] }, standard_groups = {}, standard_tags = [] }
      instance    = {}
      alm         = {}
    }
  }
  expect_failures = [var.platform]
}

run "unknown_set" {
  command = plan
  variables {
    platform = {
      conventions = { permission_sets = {}, standard_groups = { g = "nope" }, standard_tags = [] }
      instance    = {}
      alm         = {}
    }
  }
  expect_failures = [var.platform]
}

run "mqr_mode" {
  command = plan
  variables {
    overlay = { instance = { settings = { "sonar.multi-quality-mode.enabled" = "true" } } }
  }
  expect_failures = [output.instance]
}

run "setting_key" {
  command = plan
  variables {
    overlay = { instance = { multi_settings = { "other.key" = ["x"] } } }
  }
  expect_failures = [output.instance]
}

run "secured_key" {
  command = plan
  variables {
    overlay          = { instance = { secured_settings = ["sonar.plain"] } }
    secured_settings = { "sonar.plain" = "v" }
  }
  expect_failures = [output.instance]
}

run "alm_key_only" {
  command = plan
  variables {
    overlay = { alm = { legacy = { managed = false } } }
  }
  assert {
    condition     = keys(sonarqube_alm_github.this) == ["gh"] && output.alm_keys == ["gh", "legacy"]
    error_message = "key-only: not created, bindings may name it: ${jsonencode(output.alm_keys)}"
  }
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
