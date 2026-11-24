# tofu test (from modules/data, mise run modules:test): projects resolved to what modules/project
# creates; an environment with an extra, an excluded and an overridden project; data the API would refuse
# fails the plan. No provider: the data files are tests/data, the platform data is set here.
variables {
  data_dir = "tests/data"
  conventions = {
    permission_sets     = { reader = ["codeviewer", "user"], admin = ["admin", "architectureadmin"] }
    standard_groups     = { sonar-users = "reader", sonar-admins = "admin" }
    standard_tags       = ["Managed"]
    project_key_pattern = "^acme:\\S+$"
  }
  alm = { gh = { managed = true } }
}

run "main_without_options" {
  command = plan

  assert {
    condition     = keys(output.projects) == ["acme:a", "acme:b", "acme:gone"]
    error_message = "only projects/: ${jsonencode(keys(output.projects))}"
  }
  assert {
    condition     = output.projects["acme:a"].quality_gate == "Strict" && output.projects["acme:a"].tags == tolist(["managed", "service-1", "team1"])
    error_message = "team defaults by name, standard and property tags: ${jsonencode(output.projects["acme:a"])}"
  }
  assert {
    condition     = jsonencode(output.projects["acme:a"].group_permissions) == jsonencode({ sonar-admins = ["admin"], sonar-users = ["codeviewer", "user"] })
    error_message = "standard groups as permissions, architectureadmin left out: ${jsonencode(output.projects["acme:a"].group_permissions)}"
  }
}

run "environment" {
  command = plan

  variables {
    extra_projects_dirs = ["tests/data/extra"]
    exclude_projects    = ["acme:gone"]
    project_overrides   = { "acme:b" = { quality_gate = "relaxed", name = "B (test)" } }
  }

  assert {
    condition     = keys(output.projects) == ["acme:a", "acme:b", "acme:extra"]
    error_message = "extra in, excluded out: ${jsonencode(keys(output.projects))}"
  }
  assert {
    condition     = output.projects["acme:b"].quality_gate == "Relaxed" && output.projects["acme:b"].name == "B (test)"
    error_message = "the override wins over team defaults and the file: ${jsonencode(output.projects["acme:b"])}"
  }
  assert {
    condition     = output.projects["acme:extra"].team == "s2" && output.projects["acme:extra"].quality_profiles == { java = "My Java" }
    error_message = "the extra project keeps its own folder: ${jsonencode(output.projects["acme:extra"])}"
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

run "project_roles" {
  command = plan
  variables {
    project_overrides = { "acme:b" = {
      visibility              = "public", group_roles = { sonar-users = "admin", "Team X" = "reader" }, user_roles = { alice = "reader" }
      exclude_standard_groups = ["sonar-admins"]
    } }
  }
  assert {
    condition     = jsonencode(output.projects["acme:b"].group_permissions) == jsonencode({ sonar-users = ["admin"] })
    error_message = "the project's role wins, excluded groups go, public: codeviewer/user grants left out: ${jsonencode(output.projects["acme:b"].group_permissions)}"
  }
  assert {
    condition     = length(output.projects["acme:b"].user_permissions) == 0 && !contains(keys(output.projects["acme:b"].group_roles), "sonar-admins")
    error_message = "an empty grant is not managed: ${jsonencode(output.projects["acme:b"])}"
  }
}

run "unknown_set" {
  command = plan
  variables {
    project_overrides = { "acme:b" = { group_roles = { "Team X" = "developr" } } }
  }
  expect_failures = [output.projects]
}

run "unknown_user_set" {
  command = plan
  variables {
    project_overrides = { "acme:b" = { user_roles = { alice = "developr" } } }
  }
  expect_failures = [output.projects]
}

run "exclude_non_standard" {
  command = plan
  variables {
    project_overrides = { "acme:b" = { exclude_standard_groups = ["Team X"] } }
  }
  expect_failures = [output.projects]
}

run "key_pattern" {
  command = plan
  variables {
    conventions = { permission_sets = {}, standard_groups = {}, standard_tags = [], project_key_pattern = "^other:" }
  }
  expect_failures = [output.projects]
}

run "visibility" {
  command = plan
  variables {
    project_overrides = { "acme:b" = { visibility = "internal" } }
  }
  expect_failures = [output.projects]
}

run "setting_key" {
  command = plan
  variables {
    project_overrides = { "acme:b" = { settings = { "other.x" = "1" } } }
  }
  expect_failures = [output.projects]
}

run "unknown_binding_alm" {
  command = plan
  variables {
    project_overrides = { "acme:b" = { binding = { alm = "nope", repository = "acme/b" } } }
  }
  expect_failures = [output.projects]
}
