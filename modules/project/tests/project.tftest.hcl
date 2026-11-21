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
