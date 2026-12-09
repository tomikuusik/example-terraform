mock_provider "sonarqube" {}

variables {
  prevent_destroy = false
  projects = {
    "acme:a" = { name = "A", visibility = "private" }
    "acme:b" = { name = "B", visibility = "public" }
  }
  rules = {
    link              = { name = "Onboarding", url = "https://wiki.acme.example/onboard" }
    group_permissions = { "Team X" = ["admin", "codeviewer", "user"], viewers = ["codeviewer", "user"] }
    quality_gate      = "Strict"
  }
}

run "projects_and_rules" {
  command = plan
  assert {
    condition     = output.keys == tolist(["acme:a", "acme:b"]) && sonarqube_project.this["acme:b"].visibility == "public" && sonarqube_project.this["acme:a"].name == "A"
    error_message = "one project per key, with its name and visibility: ${jsonencode(output.keys)}"
  }
  assert {
    condition     = jsonencode(sort(keys(sonarqube_project_links.guide))) == jsonencode(["acme:a", "acme:b"]) && sonarqube_project_links.guide["acme:a"].url == "https://wiki.acme.example/onboard"
    error_message = "the guide link on every project"
  }
  assert {
    condition     = jsonencode({ for k, v in sonarqube_permissions.groups : k => sort(v.permissions) }) == jsonencode({ "acme:a/Team X" = ["admin", "codeviewer", "user"], "acme:a/viewers" = ["codeviewer", "user"], "acme:b/Team X" = ["admin"] })
    error_message = "one grant per project and group, codeviewer and user left out on a public project, an empty grant not managed: ${jsonencode(keys(sonarqube_permissions.groups))}"
  }
  assert {
    condition     = jsonencode(sort(keys(sonarqube_qualitygate_project_association.this))) == jsonencode(["acme:a", "acme:b"]) && sonarqube_qualitygate_project_association.this["acme:b"].gatename == "Strict"
    error_message = "the gate on every project"
  }
}

run "no_rules" {
  command = plan
  variables {
    rules = {}
  }
  assert {
    condition     = length(sonarqube_project.this) == 2 && length(sonarqube_project_links.guide) == 0 && length(sonarqube_permissions.groups) == 0 && length(sonarqube_qualitygate_project_association.this) == 0
    error_message = "without rules only the projects"
  }
}

run "bad_visibility" {
  command = plan
  variables {
    projects = { "acme:a" = { name = "A", visibility = "internal" } }
  }
  expect_failures = [var.projects]
}

run "empty_name" {
  command = plan
  variables {
    projects = { "acme:a" = { name = " ", visibility = "private" } }
  }
  expect_failures = [var.projects]
}

run "built_in_link" {
  command = plan
  variables {
    rules = { link = { name = "Homepage", url = "https://acme.example" } }
  }
  expect_failures = [var.rules]
}

run "link_without_scheme" {
  command = plan
  variables {
    rules = { link = { name = "Guide", url = "wiki.acme.example" } }
  }
  expect_failures = [var.rules]
}

run "apply" {
}

run "ui_changes_kept" {
  command = plan
  variables {
    projects = {
      "acme:a" = { name = "Renamed", visibility = "public" }
      "acme:b" = { name = "B", visibility = "public" }
    }
  }
  assert {
    condition     = sonarqube_project.this["acme:a"].name == "A" && sonarqube_project.this["acme:a"].visibility == "private"
    error_message = "a changed name or visibility plans no update (ignore_changes = all)"
  }
}
