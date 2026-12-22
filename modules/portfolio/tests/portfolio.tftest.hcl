mock_provider "sonarqube" {}

run "selects_by_tag" {
  command = plan

  variables {
    key            = "team-alpha"
    name           = "Team alpha"
    selection_mode = "TAGS"
    tags           = ["team-alpha"]
  }

  assert {
    condition     = sonarqube_portfolio.this.key == "team-alpha" && sonarqube_portfolio.this.tags == tolist(["team-alpha"]) && sonarqube_portfolio.this.visibility == "private"
    error_message = "a portfolio that selects by tag, private by default"
  }
}

run "lists_projects_and_applications" {
  command = plan

  variables {
    key            = "manual"
    name           = "Manual"
    selection_mode = "MANUAL"
    projects       = ["a", "b"]
    applications   = ["shop"]
  }

  assert {
    condition     = length(sonarqube_portfolio.this.selected_projects) == 2 && sonarqube_portfolio.this.applications == toset(["shop"])
    error_message = "a portfolio that lists its projects and applications"
  }
}

run "rejects_an_unknown_selection_mode" {
  command = plan

  variables {
    key            = "p"
    name           = "P"
    selection_mode = "ALL"
  }

  expect_failures = [var.selection_mode]
}
