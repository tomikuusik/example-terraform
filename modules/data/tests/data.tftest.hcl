# tofu test (from modules/data, mise run modules:test): an environment with an overlay, an extra,
# an excluded and an overridden project; data the API would refuse fails the plan. No provider:
# the platform data is overridden, the data files are tests/data.
override_module {
  target = module.platform
  outputs = {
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
}

variables {
  data_dir = "tests/data"
}

run "main_without_overlay" {
  command = plan

  assert {
    condition     = keys(output.projects) == ["acme:a", "acme:b", "acme:gone"]
    error_message = "only projects/: ${jsonencode(keys(output.projects))}"
  }
  assert {
    condition     = output.projects["acme:a"].quality_gate == "strict" && output.projects["acme:a"].tags == tolist(["managed", "service-1", "team1"])
    error_message = "team defaults, standard and property tags: ${jsonencode(output.projects["acme:a"])}"
  }
  assert {
    condition     = output.instance.settings == { "sonar.a" = "1", "sonar.b" = "2" } && output.conventions.project_key_pattern == "^\\S+$"
    error_message = "no overlay: the platform data as is, with defaults"
  }
}

run "environment" {
  command = plan

  variables {
    overlay = {
      instance = { settings = { "sonar.b" = null, "sonar.c" = "3" }, secured_settings = ["x.secured"] }
      alm      = { gh = null, gh2 = { url = "https://ghe.example.com/api/v3", app_id = "2", client_id = "d" }, gh3 = { managed = false } }
    }
    extra_projects_dirs = ["tests/data/extra"]
    exclude_projects    = ["acme:gone"]
    project_overrides   = { "acme:b" = { quality_gate = "relaxed", name = "B (test)" } }
  }

  assert {
    condition     = keys(output.projects) == ["acme:a", "acme:b", "acme:extra"]
    error_message = "extra in, excluded out: ${jsonencode(keys(output.projects))}"
  }
  assert {
    condition     = output.projects["acme:b"].quality_gate == "relaxed" && output.projects["acme:b"].name == "B (test)"
    error_message = "the override wins over team defaults and the file: ${jsonencode(output.projects["acme:b"])}"
  }
  assert {
    condition     = output.projects["acme:extra"].team == "s2" && output.projects["acme:extra"].quality_profiles == { java = "my-java" }
    error_message = "the extra project keeps its own folder: ${jsonencode(output.projects["acme:extra"])}"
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
    condition     = keys(output.alm) == ["gh2", "gh3"] && !output.alm.gh3.managed
    error_message = "alm: null removes, a new key adds, a key-only one is kept: ${jsonencode(output.alm)}"
  }
}

run "unknown_key" {
  command = plan
  variables {
    exclude_projects = ["acme:nope"]
  }
  expect_failures = [output.projects]
}

run "unknown_override_field" {
  command = plan
  variables {
    project_overrides = { "acme:b" = { quality_gatee = "relaxed" } }
  }
  expect_failures = [var.project_overrides]
}

# tests/data/config/applications/app.yaml lists acme:gone: excluding it leaves it out of the view.
run "exclude_listed_in_view" {
  command = plan
  variables {
    exclude_projects = ["acme:gone"]
  }
  assert {
    condition     = !contains(output.views.applications.app.projects, "acme:gone")
    error_message = "excluded project still in the application"
  }
}

run "architectureadmin" {
  command = plan
  override_module {
    target  = module.platform
    outputs = { conventions = { permission_sets = { a = ["admin", "architectureadmin"] }, standard_groups = {}, standard_tags = [] }, instance = {}, alm = {} }
  }
  expect_failures = [output.conventions]
}

run "unknown_set" {
  command = plan
  override_module {
    target  = module.platform
    outputs = { conventions = { permission_sets = {}, standard_groups = { g = "nope" }, standard_tags = [] }, instance = {}, alm = {} }
  }
  expect_failures = [output.conventions]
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
    overlay = { instance = { secured_settings = ["sonar.plain"] } }
  }
  expect_failures = [output.instance]
}

run "alm_managed_without_url" {
  command = plan
  variables {
    overlay = { alm = { gh = { app_id = "1", client_id = "c" } } }
  }
  expect_failures = [output.alm]
}

run "alm_key_only_with_url" {
  command = plan
  variables {
    overlay = { alm = { gh = { managed = false, url = "https://api.github.com" } } }
  }
  expect_failures = [output.alm]
}
