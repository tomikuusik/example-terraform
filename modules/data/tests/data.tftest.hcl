# tofu test (from modules/data, mise run modules:test): an environment with an extra, an excluded and
# an overridden project; data the API would refuse fails the plan. No provider: the data files are tests/data.
variables {
  data_dir = "tests/data"
}

run "main_without_options" {
  command = plan

  assert {
    condition     = keys(output.projects) == ["acme:a", "acme:b", "acme:gone"]
    error_message = "only projects/: ${jsonencode(keys(output.projects))}"
  }
  assert {
    condition     = output.projects["acme:a"].quality_gate == "strict" && output.projects["acme:a"].tags == tolist(["service-1", "team1"])
    error_message = "team defaults and property tags (standard ones: the stack): ${jsonencode(output.projects["acme:a"])}"
  }
  assert {
    condition     = output.projects["acme:a"].group_roles == {}
    error_message = "no standard groups here (the stack adds them): ${jsonencode(output.projects["acme:a"].group_roles)}"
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
    condition     = output.projects["acme:b"].quality_gate == "relaxed" && output.projects["acme:b"].name == "B (test)"
    error_message = "the override wins over team defaults and the file: ${jsonencode(output.projects["acme:b"])}"
  }
  assert {
    condition     = output.projects["acme:extra"].team == "s2" && output.projects["acme:extra"].quality_profiles == { java = "my-java" }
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
