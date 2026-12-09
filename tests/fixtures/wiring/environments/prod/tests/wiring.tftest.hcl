mock_provider "sonarqube" {}

override_module {
  target  = module.unmanaged
  outputs = { keys = ["acme:legacy"] }
}

variables {
  unmanaged = { "acme:legacy" = { name = "Legacy", visibility = "private" } }
}

run "plan" {
  command = plan

  assert {
    condition     = jsonencode(module.gates.all) == jsonencode({ strict = { name = "Strict", is_default = false } }) && jsonencode(module.profiles.all) == jsonencode({ java_base = { name = "Base" }, java_foo_xx_yyy = { name = "Foo XX/YYY" } })
    error_message = "the gate and the profile: ${jsonencode([module.gates.all, module.profiles.all])}"
  }
  assert {
    condition     = jsonencode(local.projects) == jsonencode({ "acme:alpha-api" = "acme:alpha-api", "acme:beta-web" = "acme:beta-web" })
    error_message = "both team folders' projects, merged: ${jsonencode(local.projects)}"
  }
  assert {
    condition     = jsonencode(keys(output.projects_resolved)) == jsonencode(keys(local.projects))
    error_message = "every project resolved: ${jsonencode(keys(output.projects_resolved))}"
  }
  assert {
    condition     = jsonencode(output.projects_resolved["acme:beta-web"].tags) == jsonencode(["fixture", "web"])
    error_message = "the conventions reach the second team: ${jsonencode(output.projects_resolved["acme:beta-web"])}"
  }
  assert {
    condition     = jsonencode(output.projects_resolved["acme:alpha-api"].group_permissions) == jsonencode({ "Team Alpha" = ["codeviewer", "user"], sonar-administrators = ["admin", "codeviewer", "scan", "user"] })
    error_message = "the team's group and the standard group: ${jsonencode(output.projects_resolved["acme:alpha-api"].group_permissions)}"
  }
  assert {
    condition     = jsonencode(module.applications.all) == jsonencode({ shop = "shop" }) && jsonencode(module.portfolios.all) == jsonencode({ everything = "everything" })
    error_message = "the application and the portfolio: ${jsonencode([module.applications.all, module.portfolios.all])}"
  }
  assert {
    condition     = jsonencode(module.own_applications.all) == jsonencode({ mine = "mine" }) && local.view_projects["acme:legacy"] == "acme:legacy"
    error_message = "the root's own application, over a team's project and a catch-all project: ${jsonencode(module.own_applications.all)}"
  }
}
