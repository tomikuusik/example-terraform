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
    condition     = output.projects["acme:a"].quality_gate == "Strict" && output.projects["acme:a"].tags == tolist(["team1", "service-1"])
    error_message = "team defaults by name, property tags: ${jsonencode(output.projects["acme:a"])}"
  }
  assert {
    condition     = length(output.projects["acme:a"].group_roles) == 0 && output.projects["acme:a"].visibility == "private"
    error_message = "only what the files set, no standard groups: ${jsonencode(output.projects["acme:a"])}"
  }
}

run "profile_rules" {
  command = plan

  assert {
    condition     = jsonencode(output.profiles["java/my-java"].rules) == jsonencode({ activate = { "java:S100" = {}, "java:S138" = { params = { max = "100" }, severity = "MAJOR" } }, deactivate = ["java:S1186"] })
    error_message = "the profile keeps its rules as the file sets them: ${jsonencode(output.profiles["java/my-java"].rules)}"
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

run "exclude_listed_in_view" {
  command = plan
  variables {
    exclude_projects = ["acme:gone"]
  }
  assert {
    condition     = !contains(output.applications.app.projects, "acme:gone")
    error_message = "excluded project still in the application"
  }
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

