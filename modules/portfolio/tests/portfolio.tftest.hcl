mock_provider "sonarqube" {}

variables {
  key          = "pf"
  name         = "PF"
  description  = "All of it"
  applications = ["app"]
}

run "manual" {
  command = plan
  variables {
    selection_mode = "MANUAL"
    projects       = ["acme:a"]
  }
  assert {
    condition     = output.key == "pf" && sonarqube_portfolio.this.selection_mode == "MANUAL" && length(sonarqube_portfolio.this.selected_projects) == 1
    error_message = "a manual portfolio with its project"
  }
}

run "regexp" {
  command = plan
  variables {
    selection_mode = "REGEXP"
    regexp         = "acme:.*"
  }
  assert {
    condition     = sonarqube_portfolio.this.regexp == "acme:.*"
    error_message = "a regexp portfolio with its regexp"
  }
}

run "tags" {
  command = plan
  variables {
    selection_mode = "TAGS"
    tags           = ["t"]
  }
  assert {
    condition     = length(sonarqube_portfolio.this.tags) == 1
    error_message = "a tags portfolio with its tag"
  }
}

run "rest" {
  command = plan
  variables {
    selection_mode = "REST"
  }
  assert {
    condition     = sonarqube_portfolio.this.selection_mode == "REST"
    error_message = "REST needs nothing else"
  }
}

run "applications_only_default" {
  command = plan
  assert {
    condition     = sonarqube_portfolio.this.selection_mode == "NONE" && length(sonarqube_portfolio.this.selected_projects) == 0
    error_message = "the default is an applications-only portfolio"
  }
}

run "description_default" {
  command = plan
  variables {
    description = null
  }
  assert {
    condition     = sonarqube_portfolio.this.description == ""
    error_message = "a null description falls back to empty"
  }
}

run "manual_without_projects" {
  command = plan
  variables {
    selection_mode = "MANUAL"
  }
  expect_failures = [var.selection_mode]
}

run "regexp_without_regexp" {
  command = plan
  variables {
    selection_mode = "REGEXP"
  }
  expect_failures = [var.selection_mode]
}

run "regexp_blank" {
  command = plan
  variables {
    selection_mode = "REGEXP"
    regexp         = " "
  }
  expect_failures = [var.selection_mode]
}

run "tags_without_tags" {
  command = plan
  variables {
    selection_mode = "TAGS"
  }
  expect_failures = [var.selection_mode]
}

run "tags_empty" {
  command = plan
  variables {
    selection_mode = "TAGS"
    tags           = []
  }
  expect_failures = [var.selection_mode]
}

run "unknown_mode" {
  command = plan
  variables {
    selection_mode = "ALL"
  }
  expect_failures = [var.selection_mode]
}

run "unknown_visibility" {
  command = plan
  variables {
    visibility = "internal"
  }
  expect_failures = [var.visibility]
}

run "empty_key" {
  command = plan
  variables {
    key = " "
  }
  expect_failures = [var.key]
}

run "empty_name" {
  command = plan
  variables {
    name = ""
  }
  expect_failures = [var.name]
}
