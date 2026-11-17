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

run "links_branch_new_code_period" {
  command = plan
  variables {
    config = {
      key             = "PAY:example"
      name            = "Example"
      links           = { Runbook = "https://wiki.acme.example/x" }
      main_branch     = "main"
      new_code_period = { type = "NUMBER_OF_DAYS", value = "14" }
    }
  }

  assert {
    condition     = sonarqube_project_links.this["Runbook"].url == "https://wiki.acme.example/x"
    error_message = "One link per entry."
  }
  assert {
    condition     = sonarqube_project_main_branch.this[0].name == "main" && sonarqube_new_code_periods.this[0].value == "14"
    error_message = "main_branch and new_code_period must be applied."
  }
}

run "binding_picks_resource_by_platform" {
  command = plan
  variables {
    config = {
      key     = "PAY:example"
      name    = "Example"
      binding = { alm = "acme-gitlab", alm_type = "gitlab", repository = "4711" }
    }
  }

  assert {
    condition     = length(sonarqube_gitlab_binding.this) == 1 && length(sonarqube_github_binding.this) + length(sonarqube_azure_binding.this) + length(sonarqube_bitbucket_binding.this) == 0
    error_message = "A gitlab binding must create exactly the gitlab binding resource."
  }
  assert {
    condition     = sonarqube_gitlab_binding.this[0].monorepo == "false"
    error_message = "monorepo defaults to false (string for the gitlab resource)."
  }
}

run "bad_new_code_period_type_fails" {
  command = plan
  variables {
    config = {
      key             = "PAY:example"
      name            = "Example"
      new_code_period = { type = "WEEKLY" }
    }
  }
  expect_failures = [var.config]
}
