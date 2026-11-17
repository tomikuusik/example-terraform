# Unit tests for one project (modules/project) - no SonarQube needed.
mock_provider "sonarqube" {}

variables {
  conventions = {
    permission_sets = {
      admin  = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
      reader = ["codeviewer", "user"]
    }
    standard_groups = { "ACME.SonarQube Admin" = "admin" }
  }
  config = {
    key         = "PAY:example"
    name        = "Example"
    group_roles = { "ACME.SonarQube Admin" = "admin", "ACME.Team Payments" = "reader" }
    user_roles  = { "ci-example" = "reader" }
    settings    = { "sonar.scm.disabled" = "true" }
  }
}

run "permission_sets_resolved" {
  command = plan

  assert {
    condition     = sonarqube_permissions.groups["ACME.Team Payments"].permissions == toset(["codeviewer", "user"])
    error_message = "reader must expand to its permissions."
  }
  assert {
    condition     = sonarqube_permissions.users["ci-example"].project_key == "PAY:example"
    error_message = "User permission must target the project."
  }
  assert {
    condition     = sonarqube_project.this.visibility == "private"
    error_message = "visibility defaults to private."
  }
  assert {
    condition     = length(sonarqube_qualitygate_project_association.this) == 0
    error_message = "No gate given - no association."
  }
}

run "exclude_standard_group" {
  command = plan
  variables {
    config = {
      key                     = "PAY:example"
      name                    = "Example"
      group_roles             = { "ACME.SonarQube Admin" = "admin" }
      exclude_standard_groups = ["ACME.SonarQube Admin"]
    }
  }

  assert {
    condition     = length(sonarqube_permissions.groups) == 0
    error_message = "Excluded standard group must not get permissions."
  }
}

run "unknown_permission_set_fails" {
  command = plan
  variables {
    config = {
      key         = "PAY:example"
      name        = "Example"
      group_roles = { "ACME.Team Payments" = "superuser" }
    }
  }

  expect_failures = [sonarqube_permissions.groups]
}

run "invalid_key_fails" {
  command = plan
  variables {
    config = { key = "pay-example", name = "Example" }
  }

  expect_failures = [var.config]
}
