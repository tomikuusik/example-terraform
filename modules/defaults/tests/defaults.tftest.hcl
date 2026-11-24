# tofu test (from modules/defaults, mise run modules:test): the platform data (set here instead of the
# defaults) after an environment's overlay. No provider.
variables {
  conventions = {
    permission_sets = { reader = ["codeviewer", "user"], admin = ["admin"] }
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
      conventions = { permission_sets = { admin = null, ops = ["scan"] }, standard_groups = { ops-team = "ops" }, standard_tags = ["test"] }
      instance    = { settings = { "sonar.b" = null, "sonar.c" = "3" }, secured_settings = ["y.secured"] }
      alm         = { gh = null, gh2 = { url = "https://ghe.example.com/api/v3", app_id = "2", client_id = "d" }, gh3 = { managed = false } }
    }
  }
  assert {
    condition     = keys(output.conventions.permission_sets) == ["ops", "reader"] && keys(output.conventions.standard_groups) == ["ops-team", "sonar-users"] && output.conventions.standard_tags == tolist(["test"])
    error_message = "conventions: maps merge per key, null removes, lists replace: ${jsonencode(output.conventions)}"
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

# Shared defaults name the integration; each environment's overlay gives its details.
run "alm_details_from_overlay" {
  command = plan
  variables {
    alm     = { gh = {} }
    overlay = { alm = { gh = { url = "https://api.github.com", app_id = "1", client_id = "c" } } }
  }
  assert {
    condition     = output.alm.gh.managed && output.alm.gh.app_id == "1"
    error_message = "the overlay fills in a key-only default: ${jsonencode(output.alm)}"
  }
}
