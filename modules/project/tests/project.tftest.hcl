mock_provider "sonarqube" {}

variables {
  key               = "acme:a"
  name              = "A"
  group_permissions = { "Team X" = ["codeviewer", "user"] }
  user_permissions  = { alice = ["user"] }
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
    links = { Runbook = "https://x", "scm-dev" = "https://y" }
  }
}

run "built_in_link" {
  command = plan
  variables {
    links = { Homepage = "https://x", CI = "https://y", issue = "https://z", Scm = "https://s", SCM_DEV = "https://d" }
  }
  expect_failures = [sonarqube_project_links.this]
}

run "binding" {
  command = plan
  variables {
    binding = { alm = "gh", repository = "acme/a" }
  }
  assert {
    condition     = length(sonarqube_github_binding.this) == 1
    error_message = "the binding is not planned"
  }
}

run "null_means_default" {
  command = plan
  variables {
    visibility = null
    tags       = null
  }
  assert {
    condition     = sonarqube_project.this.visibility == "private" && length(sonarqube_project.this.tags) == 0
    error_message = "a null from the data files falls back to the default"
  }
}
