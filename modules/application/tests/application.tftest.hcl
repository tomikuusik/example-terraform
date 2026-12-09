mock_provider "sonarqube" {}

variables {
  key      = "app"
  name     = "App"
  projects = ["acme:a", "acme:b"]
}

run "application" {
  command = plan
  assert {
    condition     = output.key == "app" && sonarqube_application.this.visibility == "private" && length(sonarqube_application.this.projects) == 2
    error_message = "a private application with its projects"
  }
}

run "null_means_default" {
  command = plan
  variables {
    visibility = null
    tags       = null
  }
  assert {
    condition     = sonarqube_application.this.visibility == "private" && length(sonarqube_application.this.tags) == 0
    error_message = "a null from the data files falls back to the default"
  }
}

run "duplicates_collapse" {
  command = plan
  variables {
    projects = ["acme:a", "acme:a"]
    tags     = ["x", "x"]
  }
  assert {
    condition     = length(sonarqube_application.this.projects) == 1 && length(sonarqube_application.this.tags) == 1
    error_message = "a set: a duplicate is one entry"
  }
}

run "key_charset" {
  command = plan
  variables {
    key = "my app"
  }
  expect_failures = [var.key]
}

run "key_digits" {
  command = plan
  variables {
    key = "123"
  }
  expect_failures = [var.key]
}

run "name_empty" {
  command = plan
  variables {
    name = " "
  }
  expect_failures = [var.name]
}

run "tag_format" {
  command = plan
  variables {
    tags = ["Team A"]
  }
  expect_failures = [var.tags]
}

run "project_key_empty" {
  command = plan
  variables {
    projects = ["acme:a", ""]
  }
  expect_failures = [var.projects]
}
