# tofu test (from modules/project): config checks. Plan only, against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  conventions = {
    permission_sets = { reader = ["codeviewer", "user"] }
    standard_groups = { sonar-users = "reader" }
  }
  config = { key = "acme:a", name = "A", group_roles = { "Team X" = "reader" }, user_roles = { alice = "reader" } }
}

run "known_sets" {
  command = plan
}

run "unknown_group_set" {
  command = plan
  variables {
    config = { key = "acme:a", name = "A", group_roles = { "Team X" = "developr" } }
  }
  expect_failures = [var.config]
}

run "unknown_user_set" {
  command = plan
  variables {
    config = { key = "acme:a", name = "A", user_roles = { alice = "developr" } }
  }
  expect_failures = [var.config]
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
