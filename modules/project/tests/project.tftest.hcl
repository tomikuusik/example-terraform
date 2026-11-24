# tofu test (from modules/project): resources from a resolved config (modules/data and modules/stack check it). Plan only,
# against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  config = { key = "acme:a", name = "A", group_permissions = { "Team X" = ["codeviewer", "user"] }, user_permissions = { alice = ["user"] } }
}

run "grants" {
  command = plan
  assert {
    condition     = keys(sonarqube_permissions.groups) == ["Team X"] && sonarqube_permissions.users["alice"].permissions == toset(["user"])
    error_message = "the given permissions, one grant each"
  }
}

run "custom_link" {
  command = plan
  variables {
    config = { key = "acme:a", name = "A", links = { Runbook = "https://x", "scm-dev" = "https://y" } }
  }
}

# SQ-47: every case variant of a built-in type
run "built_in_link" {
  command = plan
  variables {
    config = { key = "acme:a", name = "A", links = { Homepage = "https://x", CI = "https://y", issue = "https://z", Scm = "https://s", SCM_DEV = "https://d" } }
  }
  expect_failures = [sonarqube_project_links.this]
}

# No edition gating: a binding in the config is planned.
run "binding" {
  command = plan
  variables {
    config = { key = "acme:a", name = "A", binding = { alm = "gh", repository = "acme/a" } }
  }
  assert {
    condition     = length(sonarqube_github_binding.this) == 1
    error_message = "the binding is not planned"
  }
}
